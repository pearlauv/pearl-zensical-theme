// Styles for CeTZ fragments, separate from any project-specific components.
#import "@preview/cetz:0.5.3": canvas, draw
#import "@local/diagram:0.1.0" as diagram
#set page(width: auto, height: auto, margin: 0pt)
#set text(font: diagram.serif, fill: rgb("#092433"), size: 11pt)

// Drawing defaults. A later preamble can override these before architecture.typ.
#let label-font = diagram.serif
#let corner-radius = 0
#let show-icons = false
#let strokes = diagram.wires
#let pearl = (
  navy: rgb("#071e2a"),
  ink: rgb("#092433"),
  teal: rgb("#00696d"),
  lime: rgb("#c0fa69"),
  muted: rgb("#506975"),
  mist: rgb("#edf7f7"),
)
#let pearl-node(x, y, label, primary: false, accent: false, w: 172, h: 64) = {
  let box = diagram.bounds(x, y, w, h)
  let fill = if primary {
    pearl.navy
  } else if accent {
    pearl.lime
  } else {
    pearl.mist
  }
  diagram.panel(box, fill: fill, color: if primary {
    pearl.navy
  } else {
    pearl.teal
  })
  diagram.txt(
    box.cx,
    box.cy + 7,
    label,
    font: label-font,
    color: if primary { white } else { pearl.ink },
    align: "middle",
    bold: primary,
  )
}
