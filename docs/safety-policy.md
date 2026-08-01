# Safety policy

This platform is a public-source historical and near-real-time incident record. It is **not** an
operational or targeting system, and the constraints below are implemented in code, in the
database design and in the interface — not merely stated here.

## 1. Prohibited capabilities

The following are not implemented, and must not be added:

- Target recommendations or target lists
- Strike planning of any kind
- Ballistic firing calculations, trajectory, apogee or terminal profile modelling
- Interception-window or engagement-envelope calculations
- Weapon construction, fabrication, fuzing, energetic-material or warhead design information
- Guidance-system programming information
- Vulnerability analysis intended to defeat a specific defence system
- Prediction of undisclosed launch locations
- Prediction of where any military platform will travel next
- Live tracking of individual military personnel
- Precise live tracking of concealed military vehicles, aircraft, ships or submarines
- Automatic publication of personal information about ordinary individuals
- Instructions for evading radar, air defence, surveillance or law enforcement
- Automatic identification of private homes or civilian identities from media
- Bypassing private channels, paywalls, access controls, robots restrictions or platform
  protections

If a feature request requires any of the above, the answer is no, regardless of how it is framed.

## 2. Sensitivity levels

Every event carries a sensitivity level that governs how precisely and how quickly it may be
published:

| Level | Meaning | Effect |
| --- | --- | --- |
| `PUBLIC` / `STANDARD` | Completed incident, no live-position risk | Published at stored precision |
| `LIMITED` | Reduced-precision publication | Coordinates coarsened |
| `SENSITIVE` | May describe an active military position | Coarsened to the sensitive grid, publication delayed |
| `RESTRICTED` | High live-position risk | Coarsened to the restricted grid, publication delayed |

The implementation uses `STANDARD`, `SENSITIVE` and `RESTRICTED` as stored values;
`PUBLIC`/`LIMITED` describe the publication outcome of `STANDARD` with and without a coarsening
radius.

## 3. Coordinate coarsening

Implemented in `apps/api/app/core/coarsening.py`.

Coordinates for non-standard sensitivity are snapped to a grid whose cell size approximates the
configured radius:

- `SENSITIVE_COARSEN_RADIUS_M` — default 5,000 m
- `RESTRICTED_COARSEN_RADIUS_M` — default 25,000 m

The function is deterministic, so the same input always yields the same coarsened output — it does
not add noise that could be averaged away across repeated observations. The accuracy radius stored
alongside the point is never smaller than the coarsening radius, so the interface cannot imply
better precision than actually remains.

Anything from a collector whose source type may carry live platform positions (currently the
aviation and AIS adapters) is treated as `RESTRICTED` automatically. An analyst editing such an
event through the admin API cannot place it more precisely than policy allows: the coarsening is
reapplied server-side to whatever they enter.

## 4. Publication delay

`PUBLICATION_DELAY_MINUTES` (default 60) is the minimum hold applied to any event with non-standard
sensitivity. The public visibility gate requires **all** of:

1. `is_published` — an analyst has approved it
2. `publish_after` has elapsed
3. status is not `DRAFT`
4. confidence is at or above `PUBLIC_EVENT_MIN_CONFIDENCE`

This gate lives in one place (`app/core/queries.py::public_visibility_clause`) and is applied by
every public read path — list, detail, sub-resources, geo endpoints, exports and the live feed — so
an event withheld in one place cannot leak through another.

`AUTO_PUBLISH_ENABLED` defaults to `false`. With it off, nothing reaches the public interface
without a human approving it and stating a reason.

## 5. What is never published

- Heading, speed or course for any platform
- Any predicted future position
- Precise coordinates of a suspected active military platform, regardless of whether they appear
  in an AIS, ADS-B or social-media report
- User-submitted private coordinates, before review
- Protected-facility coordinates, unless already broadly public and relevant to a completed
  incident

For completed strike or explosion events, exact coordinates may be shown **only** when supported by
reliable public evidence. Otherwise the event is published at city, district or region level with
the corresponding accuracy radius. Coordinates are never fabricated: an event with no
establishable location has no coordinates at all.

## 6. Origin-to-impact arcs

When both an origin and an impact location have been publicly reported, the globe may draw an arc
between them. It is labelled a **reported origin-to-impact relationship**, never a flight path. No
trajectory, apogee or terminal profile is calculated or implied, origin uncertainty is drawn at
full width, and the user can hide all arcs.

## 7. Attribution requirements

Every event distinguishes between a reported claim, an official claim, independent corroboration,
inference, confirmed observation, a disputed claim and a retracted claim. The interface never
converts a government, military, activist, media or social-media statement into an unattributed
fact — attribution phrases extracted from the source are preserved and displayed with the claim.

## 8. Media and personal data

- No media files are downloaded, stored or redistributed. Only URLs and metadata are retained.
- No face recognition is performed on civilians.
- No attempt is made to infer a private person's identity or home address.
- Absence of detected manipulation is never presented as proof that an image is authentic.

## 9. Model use

`LLM_PROVIDER` defaults to `rules`. Deterministic rules and dictionaries keep the system fully
usable with no model present. Where a local model is configured, it may only refine classification
and summarisation. **No model output alone can promote an event to `CONFIRMED`** — that transition
requires a human review action, which is recorded in the audit trail with the reviewer's identity
and stated reason.

## 10. Reviewing this policy

Any change to coarsening radii, publication delays, the auto-publish flag or the public visibility
gate is a safety change. It should be reviewed as one, and the corresponding tests in
`tests/unit/test_safety_controls.py` updated deliberately rather than adjusted to fit new
behaviour.
