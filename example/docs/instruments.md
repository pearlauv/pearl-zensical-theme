# Onboard instruments

The public feed includes readings from temperature probes, a battery monitor
and a GPS receiver.

## Temperature probes

One probe measures the air at the back of the platform. A second probe sits
in the water. Both report degrees Celsius.

| Metric key          | Reading                                |
| ------------------- | -------------------------------------- |
| `air_temperature`   | Air temperature at the outside probe. |
| `water_temperature` | Water temperature at the submerged probe. |

## Battery monitor

The battery management system reports the remaining charge as a percentage.
A reading of 84% describes how full the battery is. It does not tell you how
quickly the solar panels are charging it.

[Find the battery reading →](guides/read.md#find-a-reading)

## GPS receiver

The GPS receiver reports latitude and longitude. The public map can show an
approximate position. A new temperature reading does not mean the GPS
position also changed.

!!! note "Use the measurement time"
    The time a page loads is not the time a sensor took a reading.
    Use the timestamp attached to the measurement.
