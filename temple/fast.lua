-- The counting parts of Temple Solver's screenshot reader (HonorCodes), Mozilla Public License 2.0: imageData, scan, edgeScore, bestMatch, diagonalEdges,
-- period, diamond, cardFrame and evenLight, line by line as in capture-match.mjs, capture-board.mjs and capture-trays.mjs. In this app's small JavaScript
-- engine they take 15 seconds and more, here a fifth of a second. fast.mjs calls them; tests/smoke_temple.py compares the answers with the originals'.
local ffi = require("ffi")
local floor, ceil, sqrt, abs, max, min = math.floor, math.ceil, math.sqrt, math.abs, math.max, math.min
local function round(v) return floor(v + 0.5) end
local images, icons, F = {}, {}, {}

local function grey(w, h, px)
  local g = ffi.new("float[?]", w * h)
  for i = 0, w * h - 1 do
    local j = i * 4
    local light = 0.25 * px[j] + 0.6 * px[j + 1] + 0.15 * px[j + 2]
    g[i] = ((light - 20) * px[j + 3]) / 255 + 20
  end
  return g
end

-- keeps the picture under that number and gives its greys back, as the bytes of 32-bit numbers
function F.image(id, w, h, bytes)
  local px = ffi.cast("const uint8_t *", bytes)
  local g = grey(w, h, px)
  images[id] = { w = w, h = h, g = g, bytes = bytes }
  return ffi.string(g, w * h * 4)
end

-- evenLight: the picture with every level changed as in the curve of 256 bytes
function F.even(from, curve)
  local s = images[from]
  local n = s.w * s.h * 4
  local a, c, b = ffi.cast("const uint8_t *", s.bytes), ffi.cast("const uint8_t *", curve), ffi.new("uint8_t[?]", n)
  for i = 0, n - 4, 4 do
    b[i], b[i + 1], b[i + 2], b[i + 3] = c[a[i]], c[a[i + 1]], c[a[i + 2]], a[i + 3]
  end
  return ffi.string(b, n)
end

-- a picture that only has greys (shrink in capture-board.mjs)
function F.greys(id, w, h, bytes)
  local g = ffi.new("float[?]", w * h)
  ffi.copy(g, bytes, w * h * 4)
  images[id] = { w = w, h = h, g = g, bytes = "" }
  return ""
end

-- a big picture at half its size: every four points become one. The reader needs no more than 1080 lines
function F.half(w, h, bytes)
  local a, W, H = ffi.cast("const uint8_t *", bytes), floor(w / 2), floor(h / 2)
  local b = ffi.new("uint8_t[?]", W * H * 4)
  for y = 0, H - 1 do
    for x = 0, W - 1 do
      local i, j = (y * 2 * w + x * 2) * 4, (y * W + x) * 4
      for c = 0, 3 do b[j + c] = (a[i + c] + a[i + 4 + c] + a[i + w * 4 + c] + a[i + w * 4 + 4 + c] + 2) / 4 end
    end
  end
  return ffi.string(b, W * H * 4)
end

function F.forget()
  images = {}
end

-- an icon's points: x, y, light, x, y, light ... as 64-bit numbers
function F.icon(bytes)
  local n = #bytes / 24
  local p = ffi.cast("const double *", bytes)
  local t = { n = n, x = ffi.new("double[?]", n), y = ffi.new("double[?]", n), lv = ffi.new("double[?]", n), weight = ffi.new("float[?]", n) }
  for i = 0, n - 1 do
    t.x[i], t.y[i], t.lv[i] = p[i * 3], p[i * 3 + 1], p[i * 3 + 2]
    t.weight[i] = t.lv[i]
  end
  icons[#icons + 1] = t
  return #icons
end

local function edge_score(s, t, cx, cy, size)
  local count, sum, squared, weight, norm, dot = 0, 0, 0, 0, 0, 0
  for i = 0, t.n - 1 do
    local x, y = cx + round(t.x[i] * size), cy + round(t.y[i] * size)
    if x >= 0 and x < s.w and y >= 0 and y < s.h then
      local light, lv = s.g[y * s.w + x], t.lv[i]
      sum, squared, weight, norm, dot = sum + light, squared + light * light, weight + lv, norm + lv * lv, dot + lv * light
      count = count + 1
    end
  end
  if count < t.n * 0.6 then return -1 end
  local contrast = max(20 * count, squared - (sum * sum) / count)
  local energy = norm - (weight * weight) / count
  if energy < 0.26 then return -1 end
  return (dot - (sum * weight) / count) / sqrt(contrast * energy) - 0.1 * (1 - count / t.n)
end

local offsets = ffi.new("int32_t[?]", 4096)
local function inner(g, weight, n, spot)
  local sum, squared, dot = 0, 0, 0
  for i = 0, n - 1 do
    local light = g[offsets[i] + spot]
    sum = sum + light
    squared = squared + light * light
    dot = dot + weight[i] * light
  end
  return dot / sqrt(max(20 * n, squared - (sum * sum) / n))
end

local function scan(s, t, x0, x1, y0, y1, size)
  local edge = round((size * 15) / 32)
  local best, bx, by = -1, nil, nil
  for i = 0, t.n - 1 do offsets[i] = round(t.x[i] * size) + s.w * round(t.y[i] * size) end
  for j = max(0, y0), min(s.h - 1, y1) do
    for k = max(0, x0), min(s.w - 1, x1) do
      local score
      if k < edge or j < edge or k + edge >= s.w or j + edge >= s.h then
        score = edge_score(s, t, k, j, size)
      else
        score = inner(s.g, t.weight, t.n, j * s.w + k)
      end
      if score > best then best, bx, by = score, k, j end
    end
  end
  return best, bx, by
end

-- for every icon: its score, x, y and size (0: nothing found), as 64-bit numbers
function F.match(id, list, x, y, sizes, rad)
  local s, names, zs = images[id], ffi.cast("const double *", list), ffi.cast("const double *", sizes)
  local out = ffi.new("double[?]", #list / 2)
  local cx, cy = round(x), round(y)
  for n = 0, #list / 8 - 1 do
    local best, bx, by, bz = -1, x, y, 0
    for z = 0, #sizes / 8 - 1 do
      local score, i, j = scan(s, icons[names[n]], cx - rad, cx + rad, cy - rad, cy + rad, zs[z])
      if score > best then best, bx, by, bz = score, i, j, zs[z] end
    end
    out[n * 4], out[n * 4 + 1], out[n * 4 + 2], out[n * 4 + 3] = best, bx, by, bz
  end
  return ffi.string(out, #list * 4)
end

function F.edges(id, pitch)
  local s = images[id]
  local w, h, g = s.w, s.h, s.g
  local span = w + ceil(h / pitch)
  local both = ffi.new("float[?]", span * 2)
  for y = 1, h - 2 do
    local offset = round(y / pitch)
    for x = 1, w - 2 do
      local i = y * w + x
      local a, b = g[i + 1] - g[i - 1], g[i + w] - g[i - w]
      local edge = abs(a + b) - abs(a - b)
      if edge > 0 then
        both[span + offset + x] = both[span + offset + x] + min(15, edge)
      else
        both[offset + w - x] = both[offset + w - x] - max(-15, edge)
      end
    end
  end
  return ffi.string(both, span * 8)
end

-- the distance between the lines, or -1
function F.period(signals, limit)
  local span = #signals / 8
  local all = ffi.cast("const float *", signals)
  local most = limit * 3
  local corr, residual = ffi.new("double[?]", most + 1), ffi.new("float[?]", span)
  for which = 0, 1 do
    local signal, sum = all + which * span, 0
    for i = -7, span - 1 do
      if i + 7 < span then sum = sum + signal[i + 7] end
      if i >= 8 then sum = sum - signal[i - 8] end
      if i >= 0 then residual[i] = signal[i] - sum / 15 end
    end
    for lag = 0, most do
      local total = 0
      for i = lag, span - 1 do total = total + residual[i] * signal[i - lag] end
      corr[lag] = corr[lag] + total
    end
  end
  if not (corr[0] > 0) then return -1 end
  local quality, step = 0, 0
  for k = 0, (limit - 30) * 4 - 1 do
    local n = 30 + k / 4
    local score = (3 * corr[round(n)] + 2 * corr[round(n * 2)] + corr[round(n * 3)]) / (6 * corr[0])
    if score > quality then quality, step = score, n end
  end
  return quality > 0.12 and step or -1
end

local ways = { { 1, -1 }, { 1, 1 }, { -1, 1 }, { -1, -1 } }
local function diamond(s, x, y, radius)
  local count, edge, inside, w, g = 0, 0, 0, s.w, s.g
  for k = 1, 4 do
    local sx, sy = ways[k][1], ways[k][2]
    for i = 1, 7 do
      local u, v = (sx * i) / 8, (sy * (8 - i) * 0.84) / 8
      local col, row = round(x + u * radius), round(y + v * radius)
      if col >= 0 and col < w and row >= 0 and row < s.h then
        count = count + 1
        edge = edge + min(66, g[row * w + col])
        inside = inside + g[round(y + v * radius * 0.84) * w + round(x + u * radius * 0.84)]
      end
    end
  end
  return count >= 14 and (edge - inside) / count or 0
end

-- the best frame of a card on that row: score, x, y as 64-bit numbers; "" without one
function F.card(id, dx, row, left, right)
  local s, best, bx, by = images[id], 21, nil, nil
  local step = max(1, round(dx / 43))
  for y = round(row - dx * 0.12), floor(row + dx * 0.12), step do
    if y >= 0 and y < s.h then
      for x = ceil(left), floor(right), step do
        local ratio = 1.06
        while ratio <= 1.16 do
          local score = diamond(s, x, y, dx * ratio)
          if score > best then best, bx, by = score, x, y end
          ratio = ratio + 0.025
        end
      end
    end
  end
  return bx and ffi.string(ffi.new("double[3]", best, bx, by), 24) or ""
end

-- cardColumn's first half: x, y, dx, score of every spot that looks like a card's frame; "" when there are too many
function F.column(id)
  local s, out, dx = images[id], {}, nil
  local w, h = s.w, s.h
  dx = max(17, h / 26)
  while dx < min(w / 2, h / 3.6, 130) do
    local step = max(1, round(dx / 24))
    for y = ceil(dx), ceil(h - dx) - 1, step do
      for x = ceil(dx * 1.05), ceil(min(w - dx, dx * 1.6)) - 1, step do
        local score = diamond(s, x, y, dx * 1.09)
        if score > 24 then
          local n = #out
          out[n + 1], out[n + 2], out[n + 3], out[n + 4] = x, y, dx, score
          if n / 4 + 1 > 2000 then return "" end
        end
      end
    end
    dx = dx * 1.05
  end
  return ffi.string(ffi.new("double[?]", #out, out), #out * 8)
end

return function(name, ...) return F[name](...) end
