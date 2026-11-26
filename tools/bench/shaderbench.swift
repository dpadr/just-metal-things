// SPDX-License-Identifier: MIT
// shaderbench: time a base fragment function against a variant on the same synthetic draw,
// in both orders, and compare their pixels. A scratch sample written for this repository.
//
// STATUS: built and run once on a tiny synthetic pair (A/A, a heavier variant, a constant variant: the
// guard tripped as intended); a sketch, so check it on your toolchain before relying on any number from it.
//
// Usage:
//   swiftc -O shaderbench.swift -o shaderbench
//   ./shaderbench base.metal variant.metal [--size 1280x720] [--layers 8] [--reps 20] [--rounds 12]
//
// Each .metal file must define
//   fragment float4 frag_main(VOut in [[stage_in]], constant Params &p [[buffer(0)]],
//                             texture2d<float> tex0 [[texture(0)]], sampler s0 [[sampler(0)]])
// VOut, Params and the vertex function come from the common header below, so both files see the
// same interface. Input data is a procedural, non-constant texture.
//
// What it guards against:
//   - a CONSTANT reference or candidate image (the run is reported invalid, exit 2): a constant
//     frame makes timing meaningless and exactness trivial;
//   - order effects: rounds alternate base-then-variant and variant-then-base;
//   - one-off noise: it reports the median of paired per-round differences, and an A/A
//     (base against base) is one command away (pass the same file twice).
import Foundation
import Metal

let common = """
#include <metal_stdlib>
using namespace metal;
struct VOut { float4 pos [[position]]; float2 uv; };
struct Params { float t; uint seed; };
vertex VOut vert_main(uint vid [[vertex_id]]) {
    float2 p = float2((vid << 1) & 2, vid & 2);            // full-screen triangle
    VOut o; o.pos = float4(p * 2.0 - 1.0, 0.0, 1.0); o.uv = p; return o;
}
"""

var args = Array(CommandLine.arguments.dropFirst())
func opt(_ name: String, _ def: String) -> String {
    if let i = args.firstIndex(of: name), i + 1 < args.count { let v = args[i + 1]; args.removeSubrange(i...i + 1); return v }
    return def
}
let sizeS = opt("--size", "1280x720").split(separator: "x").map { Int($0)! }
let layers = Int(opt("--layers", "8"))!, reps = Int(opt("--reps", "20"))!, rounds = Int(opt("--rounds", "12"))!
guard args.count == 2 else { print("usage: shaderbench base.metal variant.metal [--size WxH] [--layers N] [--reps N] [--rounds N]"); exit(64) }
let (W, H) = (sizeS[0], sizeS[1])

let dev = MTLCreateSystemDefaultDevice()!, queue = dev.makeCommandQueue()!

func pipeline(_ path: String) -> MTLRenderPipelineState {
    let src = common + "\n" + (try! String(contentsOfFile: path, encoding: .utf8))
    let lib = try! dev.makeLibrary(source: src, options: nil)
    let d = MTLRenderPipelineDescriptor()
    d.vertexFunction = lib.makeFunction(name: "vert_main"); d.fragmentFunction = lib.makeFunction(name: "frag_main")
    d.colorAttachments[0].pixelFormat = .rgba8Unorm
    let ca = d.colorAttachments[0]!                    // additive blending: the layers cannot be hidden by hidden-surface removal
    ca.isBlendingEnabled = true; ca.rgbBlendOperation = .add; ca.alphaBlendOperation = .add
    ca.sourceRGBBlendFactor = .one; ca.destinationRGBBlendFactor = .one; ca.sourceAlphaBlendFactor = .one; ca.destinationAlphaBlendFactor = .one
    return try! dev.makeRenderPipelineState(descriptor: d)
}
let pso = [pipeline(args[0]), pipeline(args[1])]

let td = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: W, height: H, mipmapped: false)
td.usage = [.renderTarget, .shaderRead]; td.storageMode = .shared
let target = dev.makeTexture(descriptor: td)!
let inD = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .rgba8Unorm, width: 256, height: 256, mipmapped: false)
let input = dev.makeTexture(descriptor: inD)!
var noise = [UInt8](repeating: 0, count: 256 * 256 * 4); var s: UInt32 = 12345
for i in 0..<noise.count { s = s &* 1664525 &+ 1013904223; noise[i] = UInt8(truncatingIfNeeded: s >> 24) }
input.replace(region: MTLRegionMake2D(0, 0, 256, 256), mipmapLevel: 0, withBytes: noise, bytesPerRow: 256 * 4)
let sd = MTLSamplerDescriptor(); sd.minFilter = .linear; sd.magFilter = .linear
let sampler = dev.makeSamplerState(descriptor: sd)!

func run(_ which: Int) -> Double {                       // GPU seconds for `reps` frames of `layers` draws
    let cb = queue.makeCommandBuffer()!
    for _ in 0..<reps {
        let rp = MTLRenderPassDescriptor()
        rp.colorAttachments[0].texture = target; rp.colorAttachments[0].loadAction = .clear
        rp.colorAttachments[0].clearColor = MTLClearColorMake(0, 0, 0, 1); rp.colorAttachments[0].storeAction = .store
        let e = cb.makeRenderCommandEncoder(descriptor: rp)!
        e.setRenderPipelineState(pso[which])
        var p: (Float, UInt32) = (0.5, 7)
        e.setFragmentBytes(&p, length: MemoryLayout.size(ofValue: p), index: 0)
        e.setFragmentTexture(input, index: 0); e.setFragmentSamplerState(sampler, index: 0)
        for _ in 0..<layers { e.drawPrimitives(type: .triangle, vertexStart: 0, vertexCount: 3) }
        e.endEncoding()
    }
    cb.commit(); cb.waitUntilCompleted()
    return cb.gpuEndTime - cb.gpuStartTime
}
func pixels() -> [UInt8] {
    var b = [UInt8](repeating: 0, count: W * H * 4)
    target.getBytes(&b, bytesPerRow: W * 4, from: MTLRegionMake2D(0, 0, W, H), mipmapLevel: 0); return b
}
func isConstant(_ b: [UInt8]) -> Bool { let f = Array(b[0..<4]); for i in stride(from: 0, to: b.count, by: 4) where Array(b[i..<i + 4]) != f { return false }; return true }
func median(_ v: [Double]) -> Double { let s = v.sorted(); let n = s.count; return n % 2 == 1 ? s[n / 2] : (s[n / 2 - 1] + s[n / 2]) / 2 }

_ = run(0); _ = run(1)                                   // warm-up
_ = run(0); let ref = pixels(); _ = run(1); let cand = pixels()
var bad = false
if isConstant(ref) { print("GUARD: base renders a CONSTANT image; timing meaningless, exactness trivial"); bad = true }
if isConstant(cand) { print("GUARD: variant renders a CONSTANT image"); bad = true }
var differ = 0, maxd = 0
for i in 0..<ref.count { let d = abs(Int(ref[i]) - Int(cand[i])); if d > 0 { differ += 1; maxd = max(maxd, d) } }
print("pixels: \(differ) differing channel values, max difference \(maxd)")

var base: [Double] = [], variant: [Double] = [], diffs: [Double] = []
for r in 0..<rounds {
    let order = r % 2 == 0 ? [0, 1] : [1, 0]
    var t = [0.0, 0.0]
    for w in order { t[w] = run(w) }
    base.append(t[0]); variant.append(t[1]); diffs.append(t[1] - t[0])
}
let mb = median(base), md = median(diffs)
print(String(format: "base %.3f ms, variant %.3f ms per %d frames; paired median difference %+.3f ms (%+.1f %%), %d rounds, both orders",
             mb * 1000, (mb + md) * 1000, reps, md * 1000, 100 * md / mb, rounds))
print("diffs (ms): " + diffs.map { String(format: "%+.3f", $0 * 1000) }.joined(separator: " "))
exit(bad ? 2 : (differ > 0 ? 1 : 0))
