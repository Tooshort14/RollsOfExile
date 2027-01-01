// Hands the counting parts of Temple Solver's screenshot reader (HonorCodes, Mozilla Public License 2.0) to fast.lua. build.py puts these functions in
// the places of the originals; slow is always the original, which does the work when there is no fast.lua (or when the test asks for it).
export const settings = { original: false }
const ready = () => !settings.original && typeof globalThis.native === 'function'

const numbers = (text) => new Float64Array(Uint8Array.fromBase64(text).buffer)
const floats = (text) => new Float32Array(Uint8Array.fromBase64(text).buffer)
const packed = (list) => new Uint8Array(list.buffer, list.byteOffset, list.byteLength).toBase64()
const call = (name, ...a) => globalThis.native(name, JSON.stringify(a))

let count = 0
const ids = new WeakMap() // picture -> its number in fast.lua
const learnt = new WeakMap() // an icon's points -> their number
function picture(image) {
  let id = ids.get(image)
  if (id) return id
  ids.set(image, (id = ++count))
  call('greys', id, image.w, image.h, packed(image.g))
  return id
}
function icon({ pts }) {
  let id = learnt.get(pts)
  if (!id) learnt.set(pts, (id = Number(call('icon', packed(Float64Array.from(pts.flatMap(({ x, y, lv }) => [x, y, lv])))))))
  return id
}

export function imageData(slow, frame) {
  if (!ready() || frame.width * frame.height < 40000) return slow(frame)
  const id = ++count
  const { width: w, height: h, data: pixels } = frame
  const image = { w, h, g: floats(call('image', id, w, h, packed(pixels))), pixels }
  ids.set(image, id)
  return image
}

export function evenLight(slow, image, stone) {
  if (!ready()) return slow(image, stone)
  const levels = new Uint8ClampedArray(1024).map((_, i) => i >> 2) // the curve: what the original makes of a picture with every level once
  const curve = slow({ w: 256, h: 1, pixels: levels }, stone).data.filter((_, i) => i % 4 === 0)
  const data = new Uint8ClampedArray(Uint8Array.fromBase64(call('even', picture(image), packed(curve))).buffer)
  return { width: image.w, height: image.h, data }
}

export function bestMatch(slow, s, types, x, y, sizes, rad, color) {
  if (!ready() || !types.length) return slow(s, types, x, y, sizes, rad, color)
  const list = packed(Float64Array.from(types, icon))
  const found = numbers(call('match', picture(s), list, x, y, packed(Float64Array.from(sizes)), rad))
  const ranked = types
    .map((t, n) => {
      const best = [...found.subarray(n * 4, n * 4 + 4)]
      if (color && t.color) best[0] -= Math.min(0.028, 0.08 * Math.hypot(color[0] - t.color[0], color[1] - t.color[1]))
      return [t.name, ...best]
    })
    .sort((a, b) => b[1] - a[1])
  return [...ranked[0], ...(ranked[1]?.slice(0, 2) ?? [null, -1])]
}

export function diagonalEdges(slow, image) {
  if (!ready()) return slow(image)
  const both = floats(call('edges', picture(image), 6 / 7))
  return [both.slice(0, both.length / 2), both.slice(both.length / 2)]
}

export function period(slow, edges, limit) {
  if (!ready()) return slow(edges, limit)
  const both = new Float32Array(edges[0].length * 2)
  both.set(edges[0])
  both.set(edges[1], edges[0].length)
  const step = Number(call('period', packed(both), limit))
  return step < 0 ? null : step
}

export function cardFrame(slow, image, dx, row, left, right) {
  if (!ready()) return slow(image, dx, row, left, right)
  const best = call('card', picture(image), dx, row, left, right)
  if (!best) return null
  const [score, x, y] = numbers(best)
  return { x, y, score, size: 2.2 * dx }
}
