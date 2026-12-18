"""CampusPass ticket shop (Week 9 task). Do NOT change this file: test it with test doubles.

TicketShop talks to four things it does not own. In your tests, replace every one of them:
  gateway : charge(card, amount) -> receipt (str), may raise PaymentDeclined;
            refund(receipt, amount) -> None
  mailer  : send(to, text) -> None
  repo    : add(order) -> order id (str); get(order_id) -> order (dict) or None; remove(order_id) -> None
  clock   : a function with no arguments that returns the current datetime
The Real* classes below are the production versions: they refuse to run in a test.
"""
from datetime import datetime

from week9.fees import cancellation_fee


class PaymentDeclined(Exception):
    """The bank refused the card."""


class RealPaymentGateway:
    """Production bank connection. Never use it in a test."""

    def charge(self, card, amount):
        raise RuntimeError("real payment in a test: use a test double")

    def refund(self, receipt, amount):
        raise RuntimeError("real refund in a test: use a test double")


class RealMailer:
    """Production e-mail server. Never use it in a test."""

    def send(self, to, text):
        raise RuntimeError("real e-mail in a test: use a test double")


class TicketShop:
    """Spec

    buy(student_id, email, card, event, seats) -> order id
      event is a dict with "id", "name", "price" (TL), "seats_left" and "starts_at" (datetime).
      1. From 22:00 (clock hour 22 or later) the shop is closed: ValueError("shop is closed").
      2. seats must be 1-6 and at most event["seats_left"], otherwise ValueError("invalid seats").
      3. amount = seats * price; an order of 4 or more seats pays 10% less (amount * 90 // 100).
      4. The card is charged once with the amount. If the bank raises PaymentDeclined, the error
         goes to the caller, nothing is saved and no e-mail is sent.
      5. The order is saved with repo.add and the student gets the e-mail
         "Order <id>: <seats> ticket(s) for <event name>, <amount> TL".

    cancel(order_id) -> refund in TL
      1. An unknown order id: ValueError("no such order").
      2. hours_before = whole hours from now (clock) to the event start; if it is negative the event
         has started: ValueError("event already started").
      3. fee = cancellation_fee(amount, hours_before, is_member); refund = amount - fee.
      4. If the refund is more than 0, gateway.refund(receipt, refund) is called once.
      5. The order is removed with repo.remove and the student gets the e-mail
         "Order <id> cancelled, refund <refund> TL".
    """

    def __init__(self, gateway, mailer, repo, clock=datetime.now):
        self.gateway = gateway
        self.mailer = mailer
        self.repo = repo
        self.clock = clock

    def buy(self, student_id, email, card, event, seats, is_member=False):
        if self.clock().hour >= 22:
            raise ValueError("shop is closed")
        if seats < 1 or seats > 6 or seats > event["seats_left"]:
            raise ValueError("invalid seats")
        amount = seats * event["price"]
        if seats >= 4:
            amount = amount * 90 // 100
        receipt = self.gateway.charge(card, amount)
        order = {"student_id": student_id, "email": email, "event": event, "seats": seats,
                 "amount": amount, "receipt": receipt, "is_member": is_member}
        order_id = self.repo.add(order)
        self.mailer.send(email, f"Order {order_id}: {seats} ticket(s) for {event['name']}, {amount} TL")
        return order_id

    def cancel(self, order_id):
        order = self.repo.get(order_id)
        if order is None:
            raise ValueError("no such order")
        hours_before = int((order["event"]["starts_at"] - self.clock()).total_seconds() // 3600)
        if hours_before < 0:
            raise ValueError("event already started")
        fee = cancellation_fee(order["amount"], hours_before, order["is_member"])
        refund = order["amount"] - fee
        if refund > 0:
            self.gateway.refund(order["receipt"], refund)
        self.repo.remove(order_id)
        self.mailer.send(order["email"], f"Order {order_id} cancelled, refund {refund} TL")
        return refund
