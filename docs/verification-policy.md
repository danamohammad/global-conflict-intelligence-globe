# Verification policy

How a report becomes an event, how events are grouped, how confidence is calculated and what each
status means. This is the reference version of the public
[methodology page](../apps/web/app/methodology/page.tsx).

## Event statuses

| Status | Meaning |
| --- | --- |
| `DRAFT` | Not yet reviewed or published. Never publicly visible. |
| `UNCONFIRMED` | At least one source reported this. Nothing more. |
| `DEVELOPING` | Reporting is still arriving; details are expected to change. |
| `PROBABLE` | Several indications agree, short of independent corroboration. |
| `CONFIRMED` | Corroborated by independent sources **and** reviewed by an analyst. |
| `DISPUTED` | Sources contradict each other, or a party has publicly denied it. |
| `RETRACTED` | Withdrawn. Stays publicly visible so the record of the error remains. |
| `ARCHIVED` | Closed, no further updates expected. Terminal. |

### Allowed transitions

Enforced by `app/core/status_machine.py`:

- `DRAFT` → `UNCONFIRMED`, `ARCHIVED`
- `UNCONFIRMED` → `DEVELOPING`, `PROBABLE`, `CONFIRMED`, `DISPUTED`, `RETRACTED`, `ARCHIVED`
- `DEVELOPING` → `PROBABLE`, `CONFIRMED`, `DISPUTED`, `RETRACTED`, `ARCHIVED`
- `PROBABLE` → `CONFIRMED`, `DISPUTED`, `RETRACTED`, `ARCHIVED`
- `CONFIRMED` → `DISPUTED`, `RETRACTED`, `ARCHIVED`
- `DISPUTED` → `DEVELOPING`, `PROBABLE`, `CONFIRMED`, `RETRACTED`, `ARCHIVED`
- `RETRACTED` → `ARCHIVED` only
- `ARCHIVED` → nothing

Two rules are load-bearing: **`DRAFT` cannot jump straight to `CONFIRMED`**, and **a retracted
event can never be promoted back to confirmed**. Both are covered by tests.

## Relevance classification

Deterministic keyword rules in `data/aliases/relevance_rules.json`, matched against
Unicode-normalised text:

- A **strong** term (a specific conflict event term, in any supported language) ⇒ `RELEVANT`
- Two or more **weak** terms with no strong term ⇒ `POSSIBLY_RELEVANT`
- An **exclude** term with no strong term ⇒ `NOT_RELEVANT`
- A known satire publisher ⇒ `SATIRE`

A strong term overrides an exclusion term: "airstrike halts football match" is relevant.

## Clustering

`workers/processing/cluster.py`. A report joins an existing event when the weighted match score is
at least `0.5`:

```text
score = 0.4 × time_score + 0.4 × distance_score + 0.2 × min(text_similarity × 2, 1.0)
```

- **Time** — 1.0 within 2 h, 0.8 within 6 h, 0.5 within 24 h, disqualifying beyond 24 h.
- **Distance** — the threshold is `25 km + both sides' accuracy radii`. Two coarse locations
  legitimately overlap, so widening by the radii prevents them being forced apart artificially.
  Beyond the threshold, disqualifying.
- **Domain** — must match, unless one side is `unclassified`.
- **Text** — word-shingle Jaccard, contributing above a 0.12 floor.

Clustering only groups. It never raises confidence by itself — grouping copies of one story is
exactly what source-independence analysis exists to detect.

## Source independence

`app/core/source_independence.py`. Reports are merged into one family when:

- they share a publisher host (registrable domain, `www.` stripped), **or**
- both hosts are known wire services, **or**
- their word-shingle similarity is ≥ 0.55, **or**
- their normalised headlines are identical.

Union-find produces the final families. The confidence score consumes
`independent_family_count`, not the raw report count.

## Confidence score

`app/core/confidence.py`. Weighted sum of components each scored 0–100, minus penalties, clamped to
0–100.

| Component | Weight | What earns it |
| --- | --- | --- |
| Independent source diversity | 30% | Independent families (dominant) plus report count |
| Geographic evidence | 20% | Precision of the geolocation method |
| Temporal consistency | 15% | How tightly report timestamps cluster |
| Media evidence | 10% | Count of attached media evidence |
| Sensor corroboration | 10% | Count of corroborating sensor observations |
| Official acknowledgement | 10% | An official body has acknowledged it |
| Analyst review | 5% | A human has reviewed it |

Geolocation method scores: explicit coordinates 100, analyst-placed 90, gazetteer city 85, named
place 80, country centroid 30, none 0. An unrecognised method scores 0 — never a guess.

### Penalties

| Penalty | Points |
| --- | --- |
| Known satire source | −40 |
| Retracted source | −25 |
| Single anonymous source | −15 |
| Suspected AI-generated media | −15 |
| Circular reporting | −12 |
| Reused media from an earlier event | −12 |
| Contradictory sensor evidence | −12 |
| Only one independent source family | −10 |
| Location inconsistency | −10 |
| A party has denied the claim | −8 |
| Timestamp inconsistency | −8 |
| Unsupported exact weapon claim | −8 |
| Heavy hedging | −6 |
| Unsupported casualty figures | −6 |

Every applied component and penalty is emitted with a human-readable explanation, stored in
`events.confidence_breakdown` and shown on the event page.

**The score never sets a status.** It ranks what a reviewer should look at first. A model output
alone can never make an event `CONFIRMED`.

## Geolocation precision

| Method | Radius | Class |
| --- | --- | --- |
| Explicit coordinates in the source | 500 m | `EXACT` |
| Gazetteer / named place | 10 km | `CITY` |
| Administrative area | 50 km | `ADMIN` |
| Country centroid | 250 km | `COUNTRY` |
| Nothing matched | — | `NONE`, no coordinates stored |

A vague phrase is never resolved to a falsely exact point; the radius widens instead.

## Weapon identification

Alias matching with word boundaries, minimum alias length 3. Match confidence is capped at **0.9**
so an association is structurally always a candidate. Statuses map as: ≥0.8 `TYPE_REPORTED`,
≥0.55 `TYPE_SUSPECTED`, otherwise `FAMILY_SUSPECTED`. `TYPE_CONFIRMED` is never produced
automatically.

## Corrections and retractions

- Corrections record the old value, new value, reason and reviewer, and are published permanently.
- Retracted events remain publicly visible, clearly marked. Deleting them would erase the public
  record of the error.
- Every state change appends an immutable `event_versions` snapshot naming the actor and reason.
