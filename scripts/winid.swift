import CoreGraphics
import Foundation
let pid = Int32(CommandLine.arguments[1])!
let l = CGWindowListCopyWindowInfo([.optionAll], kCGNullWindowID) as! [[String: Any]]
for w in l where (w[kCGWindowOwnerPID as String] as? Int32) == pid && (w[kCGWindowLayer as String] as? Int) == 0 && (w[kCGWindowIsOnscreen as String] as? Bool) == true {
  let b = w[kCGWindowBounds as String] as! [String: Any]
  if (b["Height"] as! Double) > 100 { print(w[kCGWindowNumber as String] as! Int); break }
}
