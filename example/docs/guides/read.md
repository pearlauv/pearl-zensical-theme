# Read the data feed

Find the battery level in a PEARL snapshot, then check when the reading
was made before displaying it.

## Find a reading

A snapshot groups sensor readings in a list called `metrics`. Look for the
entry whose `key` is `battery`. Read its value and unit together.

```json title="JSON"
{
  "key": "battery",
  "unit": "%",
  "value": 84,
  "state": "ok"
}
```

<small>Example excerpt. The battery reports 84% charge.</small>

## Read it in Python

Start with the decoded snapshot in a Python variable named `data`. The
order of the readings can change, so match by key instead of position.

```python title="Python"
for metric in data["metrics"]:
    if metric["key"] == "battery":
        level = metric["value"]
        if level is not None:
            print(f"{level}%")
        break
```

## Handle missing data

If the entry is missing or its value is null, display “No reading.”
When a value is present, check its timestamp before calling it current.

!!! warning "A missing value is not zero"
    A battery reading of 0% means the battery reports no charge.
    A null value means there is no reading to show.

[Look up all snapshot fields →](../reference/fields.md)
