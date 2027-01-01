// The goal "a currency room" of Rolls of Exile: one room at tier III beside the road, to take the currency in it. Temple Solver has no such goal; this makes
// a small layout for it around what already stands, and its planner (followLayout) places the cards. Mozilla Public License 2.0, like the files it uses.
import { adj, coord, pathAnchor, reachable } from './solver/connections.mjs'
import { raiseRoom, tile } from './solver/engine.mjs'
import { blank, layoutError } from './solver/blueprint.mjs'
import { planTurn } from './solver/state.mjs'
import { gameName, roman } from './names.mjs'

// what has to stand beside it for tier III (solver/engine.mjs, upgraded()). A Smithy has its own goal: it stays when you take the Infuser.
const partners = { corruption: ['thaumaturge', 'sacrifice'], alchemy: ['thaumaturge', 'thaumaturge'], thaumaturge: ['sacrifice'], sacrifice: [] }
export const moneyRooms = [...Object.keys(partners), 'smithy']
const how = {
  corruption: 'A Thaumaturge’s Laboratory and an Altar of Sacrifice next to it make it tier III. With only one of them, Quipolatl’s Medallion does the rest.',
  alchemy: 'Two Thaumaturge’s Laboratories next to it make it tier III. With only one of them, Quipolatl’s Medallion does the rest.',
  thaumaturge: 'It takes the tier of the Altar of Sacrifice next to it, and the Altar rises with every Sacrifice Room card.',
  sacrifice: 'Every Sacrifice Room card raises it by one tier. You get those cards once it stands.',
  smithy: 'A Workshop next to it and a Dynamo in reach over the Paths make it tier III.',
}
const mostTried = 60

// the shortest way over the Paths from the entrance to every tile of the road
function roads(board) {
  const active = reachable(board)
  const from = new Map([[76, null]])
  for (const i of from.keys()) for (const j of adj[i]) if (!from.has(j) && active.has(j) && board[j].id === 'path' && reachesBy(board, i, j)) from.set(j, i)
  return from
}
const reachesBy = (board, i, j) => {
  const bit = { '-9': 1, 1: 2, 9: 4, '-1': 8 }[j - i]
  const other = { 1: 4, 2: 8, 4: 1, 8: 2 }[bit]
  return !!(board[i].mask & bit) && !!(board[j].mask & other)
}

export function bestTarget(board, id) {
  const beside = partners[id]
  if (!beside) return null
  const from = roads(board)
  const length = (i) => {
    let n = 0
    for (let at = i; at !== null && at !== undefined; at = from.get(at)) n++
    return n
  }
  const free = (i, want) => i !== 76 && (!board[i] || board[i].id === want)
  const starts = []
  for (const r of from.keys())
    for (const a of adj[r]) {
      if (free(a, id)) starts.push({ r, extra: [], i: a })
      if (!board[a] && pathAnchor(board[r])) for (const b of adj[a]) if (b !== r && free(b, id) && !from.has(b)) starts.push({ r, extra: [a], i: b })
    }
  const plans = []
  for (const { r, extra, i } of starts) {
    const spots = adj[i].filter((j) => j !== r && !extra.includes(j))
    const choices = !beside.length ? [[]] : spots.flatMap((j, n) => (free(j, beside[0]) ? (beside.length < 2 ? [[j]] : spots.flatMap((k, m) => (k !== j && (beside[0] !== beside[1] || m > n) && free(k, beside[1]) ? [[j, k]] : []))) : []))
    for (const places of choices) {
      const missing = Number(!board[i]) + places.filter((j) => !board[j]).length
      const near = places.filter((j) => adj[j].some((k) => from.has(k))).length
      plans.push({ r, extra, i, places, cost: 10 * missing + 7 * extra.length + length(r) - near })
    }
  }
  plans.sort((a, b) => a.cost - b.cost || a.i - b.i)
  for (const { r, extra, i, places } of plans.slice(0, mostTried)) {
    const cells = blank()
    for (let at = r; at !== null && at !== undefined; at = from.get(at)) cells[at] = 'path'
    for (const j of extra) cells[j] = 'path'
    cells[i] = id
    places.forEach((j, n) => (cells[j] = beside[n]))
    if (!layoutError(cells)) return cells
  }
  return null
}

const standing = (board, id) => [...reachable(board)].filter((i) => board[i].id === id).sort((a, b) => board[b].t - board[a].t)[0]

// The turn for that goal. Their planner would spend Quipolatl's Medallion on what gives the most loot; here it waits for the currency room.
export function planMoney(state, id, cap) {
  const hide = (list) => list.map((item) => (item === 'upgrade' ? 'extra' : item))
  const quiet = { ...state, inventory: hide(state.inventory), ...(state.begun ? { begun: { ...state.begun, inventory: hide(state.begun.inventory) } } : {}) }
  const plan = planTurn(quiet)
  const n = state.inventory.indexOf('upgrade')
  if (!plan || plan.reroll || n < 0) return plan
  const i = standing(plan.board, id)
  if (i === undefined || plan.board[i].t !== 2 || plan.board[i].upgraded) return plan
  return { ...plan, board: raiseRoom(plan.board, i, cap), spend: [...plan.spend, { n, i }] }
}

export function moneyStep(board, id, cells) {
  const i = standing(board, id)
  const done = i !== undefined && board[i].t >= 3
  const missing = cells ? cells.flatMap((want, j) => (want && want !== 'path' && !board[j] ? [want] : [])) : []
  const names = [...new Set(missing)].map((want) => gameName(tile(want)) + (missing.filter((x) => x === want).length > 1 ? ' ×2' : ''))
  const now = i === undefined ? '' : `Now: tier ${roman[board[i].t]} at ${coord(i)}. `
  return { done, at: i === undefined ? '' : coord(i), have: now + (names.length ? `Still missing: ${names.join(', ')}.` : ''), how: how[id] }
}
