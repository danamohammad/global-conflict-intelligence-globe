# Takedown policy

## Principle

Source material can be removed. The record that it once existed cannot.

A takedown that erased an event's history would let a request quietly rewrite the past, which is
exactly the failure mode a correction policy is supposed to prevent. So removal and audit are
handled separately.

## What can be removed

- A stored excerpt from a report
- A stored source URL
- A raw report record in its entirety
- Analyst annotations containing the disputed material

## What is preserved regardless

- The event itself
- Its version history (`event_versions`)
- Its correction log (`event_corrections`)
- The audit-log entry recording that a takedown occurred, when, and on what basis

When a source is removed, the event page shows that a source was withdrawn rather than silently
displaying one fewer citation. Confidence is recalculated afterwards, since removing a source
legitimately changes how well corroborated the event is.

## Making a request

Contact the operator of the deployment. Include:

1. The event identifier, visible on the event page.
2. The specific material you are asking to have removed.
3. The basis for the request — copyright, factual inaccuracy, personal data, or legal order.
4. Contact details for follow-up.

Requests naming specific material can be acted on quickly. Requests to remove "everything about"
a topic cannot be, and will be answered with a request to be specific.

## Handling

1. The request is logged with its basis and the requester.
2. If the request is for a factual correction rather than a removal, it is handled as a correction:
   the fix is applied and published with the reason. That is usually the better outcome for
   everyone.
3. If removal is appropriate, the source material is deleted, the event is retained, an audit
   entry is written, and confidence is recomputed.
4. If the event was materially wrong, it is corrected or retracted — and a retracted event stays
   visible, marked retracted.
5. The requester is told what was done.

## What will not be done

- Removing an event solely because a party disagrees with it. That is what `DISPUTED` status and
  the claims view are for: the denial is recorded and displayed alongside the claim.
- Deleting an audit trail.
- Removing a correction or retraction after it has been published.
