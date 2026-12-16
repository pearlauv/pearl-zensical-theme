# Check sample times

A snapshot can contain readings taken at different times. Use the sample
timestamp to decide whether a value is recent enough to display.

## Choose a timestamp

| Timestamp | Meaning |
| --- | --- |
| `generated_at` | Creation time of the response. |
| `last_sample_at` | Time of the most recent valid measurement. |
| `fix_timestamp` | Time of the older of the two coordinate samples. |

## Compare two readings

Imagine a battery reading at 14:01 UTC and a temperature reading at 14:04 UTC.
At 14:05, the battery reading is four minutes old. The temperature reading
is only one minute old.

## Report a gap

If a reading is older than the interval you consider acceptable, label it
as stale and show its timestamp. If it has no timestamp, its age is unknown.

[Review the snapshot fields →](../reference/fields.md)
