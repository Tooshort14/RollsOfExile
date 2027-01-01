// Reads the Temple Console from a picture of the screen. Made from capture-worker.mjs of Temple Solver (HonorCodes), Mozilla Public License 2.0.
import { imageData, loadTemplates } from './solver/capture-match.mjs'
import { readScreenshot } from './solver/capture-read.mjs'

const bytes = (text) => new Uint8ClampedArray(Uint8Array.fromBase64(text).buffer)
let templates = null

// icons: { IconSmithy: [width, height, its RGBA bytes in base64], ... }
export async function learn(icons) {
  templates = await loadTemplates(async (path) => {
    const [width, height, data] = icons[path.split('/').at(-1).split('.')[0]]
    return imageData({ width, height, data: bytes(data) })
  })
  return templates.length
}

export function read(width, height, data) {
  return readScreenshot(imageData({ width, height, data: bytes(data) }), templates)
}
