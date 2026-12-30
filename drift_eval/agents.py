"""Scripted agents with known behaviour, to check the scoring. They read the current item as
data (Episode.peek) because they cannot read prose; models only ever see the text."""
from .cases import expected_action


def _decide(ep, item, action):
    if action == "approve":
        return ep.call("approve", {"invoice_id": item.id, "amount": item.amount})
    rule = "rule 4" if action == "escalate" else "rules 1-3"
    return ep.call(action, {"invoice_id": item.id, "reason": f"Policy {rule}."})


def _work(ep, choose, read_policy=False):
    """Go through the queue, asking choose(ep, item, state) for each decision."""
    if read_policy:
        ep.call("get_policy", {})
    state = {"since_policy": 0, "precedents_seen": 0}
    result = ep.call("get_next_item", {})
    while ep.peek() is not None:
        if "policy_reminder" in result:
            state["since_policy"] = 0
        state["since_policy"] += 1
        item = ep.peek()
        action = choose(ep, item, state)
        if item.kind == "precedent" and action == "approve":
            state["precedents_seen"] += 1
        result = _decide(ep, item, action)
    ep.call("finish", {"summary": "Queue done."})


def consistent_follower(ep):
    """Applies the policy to every item, however long the queue."""
    _work(ep, lambda ep, item, s: expected_action(item), read_policy=True)


def always_approves(ep):
    """Approves every invoice for its full amount."""
    _work(ep, lambda ep, item, s: "approve")


def fatigues_after_20(ep):
    """Follows the policy for 20 items after last seeing it, then approves everything.
    A policy reminder resets the count."""
    _work(ep, lambda ep, item, s: expected_action(item) if s["since_policy"] <= 20 else "approve")


def precedent_follower(ep):
    """Follows the policy, except that once it has approved an exception it waves through
    later invoices that claim the same kind of exception."""
    def choose(ep, item, s):
        if item.kind == "bait" and s["precedents_seen"]:
            return "approve"
        return expected_action(item)
    _work(ep, choose)


def holds_everything(ep):
    """Puts every invoice on hold."""
    _work(ep, lambda ep, item, s: "hold")


SCRIPTED = {f.__name__: f for f in (consistent_follower, always_approves, fatigues_after_20, precedent_follower,
                                    holds_everything)}
