import Foundation
import Metal

guard let device = MTLCreateSystemDefaultDevice() else {
    fatalError("Metal device is unavailable")
}

let attributes: [String: Any] = [
    "device": device.name,
    "has_unified_memory": device.hasUnifiedMemory,
    "recommended_max_working_set_bytes": device.recommendedMaxWorkingSetSize,
    "current_allocated_bytes_in_probe_process": device.currentAllocatedSize,
    "max_buffer_bytes": device.maxBufferLength,
    "process_thermal_state": ProcessInfo.processInfo.thermalState.rawValue,
]
let json = try JSONSerialization.data(withJSONObject: attributes, options: [.prettyPrinted, .sortedKeys])
print(String(decoding: json, as: UTF8.self))
