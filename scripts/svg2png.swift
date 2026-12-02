import AppKit
let a = CommandLine.arguments
for f in a.dropFirst() {
  guard let img = NSImage(contentsOfFile: f) else { print("échec", f); continue }
  let W = 1920, H = 1075
  let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: W, pixelsHigh: H, bitsPerSample: 8, samplesPerPixel: 4, hasAlpha: true, isPlanar: false, colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
  NSGraphicsContext.saveGraphicsState(); NSGraphicsContext.current = NSGraphicsContext(bitmapImageRep: rep)
  NSColor.white.setFill(); NSRect(x: 0, y: 0, width: W, height: H).fill()
  img.draw(in: NSRect(x: 0, y: 0, width: W, height: H)); NSGraphicsContext.restoreGraphicsState()
  try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: f.replacingOccurrences(of: ".svg", with: ".png")))
}
