// SPDX-License-Identifier: MIT
// boundarybench: what does a render-pass boundary cost on this GPU, for content you choose?
// A scratch sample written for this repository.
//
// It encodes the same N full-screen draws three ways in one command buffer and times each with
// GPU timestamps:
//   merged    one render pass containing N draws                       (no boundaries)
//   split     N render passes of one draw each, attachments loaded and stored  (N boundaries)
//   split-dc  as split, but the load action is dontCare and the store is store (cheaper boundary)
// Each draw runs a fragment shader of `--trips` loop trips so the passes are not trivially empty.
//
// STATUS: built and run once on a tiny synthetic case; its numbers are NOT evidence about any
// application. The first version used opaque draws, so the merged pass let hidden-surface removal
// skip shading that every split pass had to do, and most of the reported "boundary cost" was shading:
// the draws now use additive blending, so no draw can be removed in any mode. Synthetic content flatters boundaries (cleared, untouched tiles make them
// nearly free): use it to see the SHAPE of the cost, then bench your own content beside its
// real neighbours (see cards/pass-fusion.md and method/measuring.md).
//
// Usage: swiftc -O boundarybench.swift -o boundarybench && ./boundarybench [--size 1280x720] [--passes 16] [--trips 8] [--rounds 12]
import Foundation
import Metal

var args = Array(CommandLine.arguments.dropFirst())
func opt(_ n: String, _ d: String) -> String {
    if let i = args.firstIndex(of: n), i + 1 < args.count { let v = args[i + 1]; args.removeSubrange(i...i + 1); return v }
    return d
}
let sz = opt("--size", "1280x720").split(separator: "x").map { Int($0)! }
let N = Int(opt("--passes", "16"))!, work = Int(opt("--trips", "8"))!, rounds = Int(opt("--rounds", "12"))!
let (W, H) = (sz[0], sz[1])

let src = """
#include <metal_stdlib>
using namespace metal;
struct VOut { float4 pos [[position]]; float2 uv; };
vertex VOut vert(uint vid [[vertex_id]]) {
    float2 p = float2((vid << 1) & 2, vid & 2); VOut o; o.pos = float4(p * 2.0 - 1.0, 0, 1); o.uv = p; return o; }
fragment float4 frag(VOut in [[stage_in]], constant int &work [[buffer(0)]]) {
    float4 c = float4(in.uv, 0.5, 1.0);
    for (int i = 0; i < work; ++i) c = c * 0.97 + 0.03 * float4(sin(c.y * 3.1 + float(i)), cos(c.x * 2.3), c.z, 1.0);
    return c; }
"""
let dev = MTLCreateSystemDefaultDevice()!, queue = dev.makeCommandQueue()!
let lib = try! dev.makeLibrary(source: src, options: nil)
let pd = MTLRenderPipelineDescriptor()
pd.vertexFunction = lib.makeFunction(name: "vert"); pd.fragmentFunction = lib.makeFunction(name: "frag")
pd.colorAttachments[0].pixelFormat = .rgba16Float
let ca = pd.colorAttachments[0]!
ca.isBlendingEnabled = true                                   // additive: no draw can be hidden by a later one, so hidden-surface removal cannot
ca.rgbBlendOperation = .add; ca.alphaBlendOperation = .add     // skip shading in the merged pass and bias the comparison
ca.sourceRGBBlendFactor = .one; ca.destinationRGBBlendFactor = .one
ca.sourceAlphaBlendFactor = .one; ca.destinationAlphaBlendFactor = .one
let pso = try! dev.makeRenderPipelineState(descriptor: pd)
let td = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba16Float, width: W, height: H, mipmapped: false)
td.usage = [.renderTarget]; td.storageMode = .private
let target = dev.makeTexture(descriptor: td)!

func pass(_ cb: MTLCommandBuffer, load: MTLLoadAction) -> MTLRenderCommandEncoder {
    let rp = MTLRenderPassDescriptor()
    rp.colorAttachments[0].texture = target; rp.colorAttachments[0].loadAction = load
    rp.colorAttachments[0].clearColor = MTLClearColorMake(0, 0, 0, 1); rp.colorAttachments[0].storeAction = .store
    let e = cb.makeRenderCommandEncoder(descriptor: rp)!
    e.setRenderPipelineState(pso); var w = Int32(work); e.setFragmentBytes(&w, length: 4, index: 0)
    return e
}
func run(_ mode: String) -> Double {                   // GPU seconds for one frame of N draws
    let cb = queue.makeCommandBuffer()!
    if mode == "merged" {
        let e = pass(cb, load: .clear)
        for _ in 0..<N { e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3) }
        e.endEncoding()
    } else {
        for i in 0..<N {
            let e = pass(cb, load: mode == "split" ? (i == 0 ? .clear : .load) : .dontCare)
            e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3); e.endEncoding()
        }
    }
    cb.commit(); cb.waitUntilCompleted()
    return cb.gpuEndTime - cb.gpuStartTime
}
func median(_ v: [Double]) -> Double { let s = v.sorted(); let n = s.count; return n % 2 == 1 ? s[n / 2] : (s[n / 2 - 1] + s[n / 2]) / 2 }

let modes = ["merged", "split", "split-dc"]
for m in modes { _ = run(m) }                           // warm-up
var t: [String: [Double]] = [:]
for r in 0..<rounds {
    for m in (r % 2 == 0 ? modes : modes.reversed()) { t[m, default: []].append(run(m)) }   // both orders
}
let base = median(t["merged"]!)
print("size \(W)x\(H), \(N) draws, work \(work), rounds \(rounds); GPU ms per frame (median)")
for m in modes {
    let v = median(t[m]!)
    print(String(format: "%-9@ %8.3f ms   %+7.3f ms against merged   (%+.1f %%)   per extra boundary %+.1f us", m as NSString, v * 1000, (v - base) * 1000, 100 * (v - base) / base, (v - base) * 1e6 / Double(N - 1)))
}
