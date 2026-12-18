"""
mutate.py: a small mutation testing tool for the SEN-403 tasks (version for Week 9).

It does what mutmut does, but it runs on Windows, macOS and Linux (no WSL needed):
it makes small changes (mutants) to one module (default week9/ticket_shop.py), runs your tests
against every mutant and tells you which mutants survived.

Usage, in the root of your repository (where test_week9.py is):
    python mutate.py                                  mutants of week9/ticket_shop.py
    python mutate.py --module week9/fees.py           mutants of your cancellation_fee
    python mutate.py --only TicketShop.cancel         only one method (faster while you work)
    python mutate.py --show TicketShop.buy.07         print one mutant as a diff
    python mutate.py --list                           list all mutants without running anything
Options: --tests test_week9.py  --jobs 4  --timeout 30

Your code and test file are never changed: every mutant is written to a temporary folder.
A full run (no --only) also writes week9_mutation.json; it is for you, it is not graded.
"""
import argparse
import ast
import copy
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

VERSION = "1.1"
MODULE = Path("week9") / "ticket_shop.py"
OUTPUT = "week9_mutation.json"

ORDER_OPS = [ast.Lt, ast.LtE, ast.Gt, ast.GtE]
SYMBOL = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!=",
          ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.FloorDiv: "//",
          ast.And: "and", ast.Or: "or"}
BIN_SWAP = {ast.Add: [ast.Sub], ast.Sub: [ast.Add], ast.Mult: [ast.Div], ast.FloorDiv: [ast.Div]}


# ------------------------------------------------------------------ mutant generation
def _docstrings(tree):
    ids = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) \
                    and isinstance(first.value.value, str):
                ids.add(id(first.value))
    return ids


def _sites(tree):
    """Every node of every function, in a fixed order, with its function and enclosing statement."""
    doc = _docstrings(tree)
    out = []
    for name, func in _functions(tree):

        def visit(node, stmt):
            if isinstance(node, ast.stmt):
                stmt = node
            if id(node) not in doc:
                out.append((name, node, stmt))
            for child in ast.iter_child_nodes(node):
                visit(child, stmt)
        for st in func.body:
            visit(st, st)
    return out


def _functions(tree):
    """Module functions and class methods, in file order: ('f', node) or ('Class.method', node)."""
    for top in tree.body:
        if isinstance(top, ast.FunctionDef):
            yield top.name, top
        elif isinstance(top, ast.ClassDef) and not top.name.startswith("Real"):   # Real*: production stand-ins
            for item in top.body:
                if isinstance(item, ast.FunctionDef):
                    yield f"{top.name}.{item.name}", item


def _header(stmt):
    """One readable line for a statement: 'if x > 1:' rather than the whole block."""
    if isinstance(stmt, ast.If):
        return f"if {ast.unparse(stmt.test)}:"
    return ast.unparse(stmt).splitlines()[0]


def basic_mutations(node):
    """(description, change function) pairs for one node. The change function edits a copy in place."""
    muts = []
    if isinstance(node, ast.Compare):
        for k, op in enumerate(node.ops):
            t = type(op)
            if t in ORDER_OPS:
                for new in ORDER_OPS:
                    if new is not t:
                        muts.append((f"{SYMBOL[t]} -> {SYMBOL[new]}",
                                     lambda n, k=k, new=new: n.ops.__setitem__(k, new())))
            elif t in (ast.Eq, ast.NotEq):
                new = ast.NotEq if t is ast.Eq else ast.Eq
                muts.append((f"{SYMBOL[t]} -> {SYMBOL[new]}", lambda n, k=k, new=new: n.ops.__setitem__(k, new())))
    elif isinstance(node, ast.Constant) and type(node.value) is int:
        for d in (1, -1):
            muts.append((f"{node.value} -> {node.value + d}", lambda n, d=d: setattr(n, "value", n.value + d)))
    elif isinstance(node, ast.Constant) and isinstance(node.value, str):
        muts.append((f"'{node.value}' -> 'XX{node.value}XX'",
                     lambda n: setattr(n, "value", "XX" + n.value + "XX")))
    elif isinstance(node, ast.BoolOp):
        new = ast.Or if isinstance(node.op, ast.And) else ast.And
        muts.append((f"{SYMBOL[type(node.op)]} -> {SYMBOL[new]}", lambda n, new=new: setattr(n, "op", new())))
    elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
        muts.append(("call removed", ("STMT", lambda: ast.Pass())))
    elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        muts.append(("'not' removed", "UNWRAP"))
    elif isinstance(node, (ast.BinOp, ast.AugAssign)) and type(node.op) in BIN_SWAP:
        for new in BIN_SWAP[type(node.op)]:
            old = SYMBOL[type(node.op)] + ("=" if isinstance(node, ast.AugAssign) else "")
            muts.append((f"{old} -> {SYMBOL[new]}{'=' if isinstance(node, ast.AugAssign) else ''}",
                         lambda n, new=new: setattr(n, "op", new())))
    return muts


def _apply(tree, index, change):
    """Copy the tree and apply one change to the node at this site index."""
    new = copy.deepcopy(tree)
    sites = _sites(new)
    func, node, stmt = sites[index]
    if change == "UNWRAP":                       # replace 'not x' with 'x' in its parent
        for parent in ast.walk(new):
            for field, value in ast.iter_fields(parent):
                if value is node:
                    setattr(parent, field, node.operand)
                elif isinstance(value, list) and any(v is node for v in value):
                    value[[i for i, v in enumerate(value) if v is node][0]] = node.operand
    elif callable(change):
        change(node)
    else:                                        # a whole new statement or expression
        change_kind, payload = change
        if change_kind == "STMT":
            for parent in ast.walk(new):
                for field, value in ast.iter_fields(parent):
                    if isinstance(value, list) and any(v is node for v in value):
                        value[[i for i, v in enumerate(value) if v is node][0]] = payload()
        elif change_kind == "TEST":
            node.test = payload()
    ast.fix_missing_locations(new)
    return new, stmt


def generate(source, extra=None):
    """All mutants of the module: list of dicts with id, function, line, description, before, after, code.
    extra(node) may return more (description, change) pairs; their ids get an 'h' (used by the grader)."""
    tree = ast.parse(source)
    mutants, counter = [], {}
    passes = [("", basic_mutations)] + ([("h", extra)] if extra else [])
    for tag, rule in passes:
        for index, (func, node, stmt) in enumerate(_sites(tree)):
            for desc, change in rule(node):
                new_tree, new_stmt = _apply(tree, index, change)
                counter[(func, tag)] = counter.get((func, tag), 0) + 1
                new_func = dict(_functions(new_tree))[func]
                before = _header(stmt)
                after_stmt = next((s for s in ast.walk(new_func) if isinstance(s, ast.stmt)
                                   and getattr(s, "lineno", None) == stmt.lineno), None)
                after = _header(after_stmt) if after_stmt is not None else "(statement removed)"
                if after == before and isinstance(change, tuple) and change[0] == "STMT":
                    after = "pass"
                mutants.append({"id": f"{func}.{tag}{counter[(func, tag)]:02d}", "function": func,
                                "line": stmt.lineno, "description": desc, "before": before, "after": after,
                                "code": ast.unparse(new_tree) + "\n"})
    return mutants


# ------------------------------------------------------------------ running the tests
def sha256_text(path):
    data = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def run_tests(workdir, test_name, timeout, extra_args=()):
    """Run pytest in workdir. Returns 'passed', 'failed' or 'timeout'."""
    cmd = [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", test_name, *extra_args]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        r = subprocess.run(cmd, cwd=workdir, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        return "timeout", ""
    out = r.stdout.decode("utf-8", errors="replace")
    return ("passed" if r.returncode == 0 else "failed"), out


def make_workdir(base, code, test_file):
    work = Path(tempfile.mkdtemp(dir=base))
    shutil.copytree(MODULE.parent, work / MODULE.parent.name,
                    ignore=shutil.ignore_patterns("__pycache__"))
    (work / MODULE.parent.name / MODULE.name).write_text(code, encoding="utf-8")
    shutil.copy(test_file, work / Path(test_file).name)
    return work


def main():
    global MODULE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tests", default="test_week9.py")
    ap.add_argument("--module", default=str(MODULE), help="the module to mutate")
    ap.add_argument("--only", help="only the mutants of this function")
    ap.add_argument("--show", help="print one mutant, e.g. gym_fee.07")
    ap.add_argument("--list", action="store_true", help="list the mutants and stop")
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("--timeout", type=int, default=30, help="seconds per mutant")
    args = ap.parse_args()
    MODULE = Path(args.module)
    if not MODULE.exists():
        sys.exit(f"{MODULE} not found. Run this in the root of your repository.")
    source = MODULE.read_text(encoding="utf-8")
    mutants = generate(source)

    if args.show or args.list:
        chosen = [m for m in mutants if not args.show or m["id"] == args.show]
        if not chosen:
            sys.exit(f"No mutant called {args.show}. Use --list to see them all.")
        for m in chosen:
            print(f"{m['id']:<20} line {m['line']:<3} {m['description']}")
            if args.show:
                print(f"  - {m['before']}\n  + {m['after']}")
        return

    if not Path(args.tests).exists():
        sys.exit(f"{args.tests} not found. Run this in the root of your repository.")
    if args.only:
        mutants = [m for m in mutants if m["function"] == args.only]
        if not mutants:
            sys.exit(f"No function called {args.only}. Use --list to see the names.")

    base = Path(tempfile.mkdtemp(prefix="mutate_"))
    try:
        print(f"mutate.py {VERSION}: checking that {args.tests} passes on the real code ...")
        status, out = run_tests(make_workdir(base, source, args.tests), Path(args.tests).name, 120)
        if status != "passed":
            print(out[-3000:])
            sys.exit("Your tests must all pass on the real code first (see the output above). "
                     "A test that fails on correct code would 'kill' every mutant.")

        print(f"{len(mutants)} mutants, {args.jobs} at a time. This can take a minute or two.")
        start = time.time()
        results = {}

        def one(m):
            work = make_workdir(base, m["code"], args.tests)
            st, _ = run_tests(work, Path(args.tests).name, args.timeout)
            shutil.rmtree(work, ignore_errors=True)
            return m["id"], st

        done = 0
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as pool:
            for mid, st in pool.map(one, mutants):
                results[mid] = st
                done += 1
                if done % 10 == 0 or done == len(mutants):
                    print(f"  {done}/{len(mutants)}", flush=True)
    finally:
        shutil.rmtree(base, ignore_errors=True)

    survived = [m for m in mutants if results[m["id"]] == "passed"]
    killed = len(mutants) - len(survived)
    timeouts = sum(1 for v in results.values() if v == "timeout")
    score = 100.0 * killed / len(mutants) if mutants else 0.0
    print(f"\nkilled {killed}  survived {len(survived)}  timeout {timeouts}   "
          f"score {score:.1f}%   ({time.time() - start:.0f} s)")
    if survived:
        print("\nSurvivors (each one is a missing test, or an equivalent mutant):")
        for m in survived:
            print(f"  {m['id']:<18} line {m['line']:<3} {m['description']}")
            print(f"      - {m['before']}\n      + {m['after']}")

    if args.only:
        print(f"\n--only run: {OUTPUT} was not written.")
        return
    report = {
        "tool": f"mutate.py {VERSION}",
        "created": datetime.now().astimezone().isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "module_sha256": sha256_text(MODULE),
        "tests_file": Path(args.tests).name,
        "tests_sha256": sha256_text(args.tests),
        "total": len(mutants), "killed": killed, "survived": len(survived),
        "score": round(score, 1),
        "survivors": [{"id": m["id"], "line": m["line"], "description": m["description"],
                       "before": m["before"], "after": m["after"]} for m in survived],
        "results": {m["id"]: results[m["id"]] for m in mutants},
    }
    Path(OUTPUT).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {OUTPUT} (for you; it is not graded).")


if __name__ == "__main__":
    main()
