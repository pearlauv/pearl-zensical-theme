// Load after preamble.typ. Geometry and text share the same top-left coordinates.
#import diagram: *
#let muted = rgb("#303b45")
#let tint = rgb("#f0f2f4")
#let netfill = rgb("#eaf0f5")
#let header-height = 60
#let driver-pad = 16
#let driver-gap = 16
#let head-size = 13.6
#let io = strokes.direct.paint

#let txt = diagram.txt.with(font: label-font)
#let panel = diagram.panel.with(radius: corner-radius)
#let icon(..args) = if show-icons { diagram.icon(..args) }
#let wire = diagram.wire.with(strokes: strokes)
#let caption = diagram.caption.with(strokes: strokes)
#let vertical = diagram.vertical.with(strokes: strokes)

#let diagram-title(w, name, subtitle) = {
  txt(60, 80, name, size: 23, bold: true)
  txt(62, 121, subtitle, color: muted)
  segment((60, 150), (w - 60, 150), color: edge, width: 0.8pt)
}

#let legend-key(x, y, kind, label) = {
  wire(kind, (x, y), (x + 88, y))
  txt(x + 107, y + 7, label, size: 11)
}

#let platform(b, key, name, desc) = {
  panel(b)
  icon(key, b.x + 39, b.cy, 32)
  txt(
    b.x + (if show-icons { 70 } else { 23 }),
    b.y + 39,
    name,
    size: 12,
    bold: true,
  )
  txt(b.right - 28, b.y + 38, desc, size: 11, color: muted, align: "end")
}

#let network(b, name, desc) = {
  panel(b, color: blue, fill: netfill)
  icon("link", b.x + 39, b.cy, 35)
  txt(
    b.x + (if show-icons { 70 } else { 23 }),
    b.y + 48,
    name,
    color: blue,
    bold: true,
    size: 13,
  )
  txt(b.right - 23, b.y + 47, desc, color: blue, align: "end")
}

// Align the external participant, network ports and service on one centerline.
#let participant(b, net, key, name, desc, offset, outbound: false) = {
  let x = b.cx
  icon(key, x - offset, net.y - 97, 40)
  txt(x, net.y - 103, name, size: 13, bold: true, align: "middle")
  txt(x, net.y - 74, desc, size: 11, color: muted, align: "middle")
  wire("traffic", (x, net.y - 58), (x, net.y), both: true)
  wire("traffic", (x, b.y), (x, net.bottom), both: not outbound)
}

#let service(b, key, name, strong: false) = {
  panel(
    b,
    color: if strong { ink } else { edge },
    width: if strong { 1.1pt } else { 0.8pt },
  )
  let h = header-height
  if not show-icons {
    panel(
      bounds(b.x + 1.2, b.y + 1.2, b.w - 2.4, h - 1.2),
      color: none,
      fill: tint,
    )
  }
  segment((b.x, b.y + h), (b.right, b.y + h), width: 0.5pt)
  icon(key, b.x + 38, b.y + h / 2, 34)
  txt(
    b.x + (if show-icons { 69 } else { 23 }),
    b.y + 40,
    name,
    size: head-size,
    bold: true,
  )
}

#let bullets(b, first, rows) = {
  for (n, (key, label)) in rows.enumerate() {
    let y = b.y + first + 48 * n
    if show-icons {
      icon(key, b.x + 32, y - 8, 23, color: io)
    } else {
      panel(bounds(b.x + 24, y - 11, 7, 7), fill: ink, color: none)
    }
    txt(b.x + 50, y, label, size: 12)
  }
}

#let service-row(b, key, name, desc, items) = {
  service(b, key, name)
  txt(b.right - 23, b.y + 41, desc, size: 11, align: "end")
  let n = items.len()
  let w = (b.w - 2 * 23 - (n - 1) * driver-gap) / n
  let h = b.h - header-height - 2 * driver-pad
  for (i, (symbol, label)) in items.enumerate() {
    let r = bounds(
      b.x + 23 + i * (w + driver-gap),
      b.y + header-height + driver-pad,
      w,
      h,
    )
    panel(r, color: rule)
    icon(symbol, r.x + 37, r.cy, 31, color: io)
    txt(
      r.cx + (if show-icons { 13 } else { 0 }),
      r.cy + 9,
      label,
      size: 12.5,
      bold: true,
      align: "middle",
    )
  }
}
