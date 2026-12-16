# Snapshot fields

A snapshot contains the latest readings, recent samples and an optional
position. The fields below describe the public data bridge format.

## Snapshot

| Field | Meaning |
| --- | --- |
| `generated_at` | UTC time when the response was created. |
| `ttl_seconds` | How long the response can be reused, in seconds. |
| `metrics` | List of configured sensor readings. |
| `position` | Position object, or null when not available. |
| `status` | Overall response status. |

## Measurements

Each entry in the `metrics` list describes one measurement.

| Field | Meaning |
| --- | --- |
| `key` | Stable identifier such as `battery`. |
| `unit` | Unit used for the value and its samples. |
| `value` | Latest valid number, or null. |
| `state` | One of `ok`, `caution`, `alert` or `unknown`. |
| `last_sample_at` | Time of the latest valid reading, or null. |
| `samples` | Time series. Each point has a timestamp (`ts`) and a value. |

## Position

| Field | Meaning |
| --- | --- |
| `lat`, `lon` | Latitude and longitude in degrees. |
| `fix_timestamp` | Time of the older coordinate sample. |
| `accuracy_m` | Estimated position accuracy in metres, if available. |
| `randomized` | Whether an offset was applied to the public position. |

## Service status

The `status` field describes the response, not the health of each instrument.
Check individual readings even when the response is marked `ok`.

| Status | Meaning |
| --- | --- |
| `ok` | The bridge reported no query errors. |
| `partial` | Some queries failed, but a measurement was available. |
| `error` | Queries failed and no metric value was available. |

[Check the age of a reading →](../guides/time.md)
