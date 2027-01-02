// How many runs until a currency room stands at tier III, for the numbers in poe2_temple.py (RUNS). Made-up games from an empty temple with the page's own planner:
//   node temple/simulate.mjs [rooms, or "all"] [games] [the share of Paths among the cards, 1/3 when left out]
// What it assumes: 6 cards a run, a third of them Paths (Temple Solver's rule; the wiki says about half, so the numbers in the app are a range of both), every other room as likely as the next. Closing the temple takes 11% of the tiles
// (players measured 10 to 13%), loose ends first; a lost tile that holds others becomes a Path. No medallions, no boss fights, tiers up to III. With an Altar of
// Sacrifice on the board one Sacrifice Room card comes every run.
import { initial, planTurn } from './solver/state.mjs'
import { adjustTiers, paths, tile } from './solver/engine.mjs'
import { offered } from './solver/rooms.mjs'
import { looseTiles, reachable } from './solver/connections.mjs'
import { encodeLayout } from './solver/target.mjs'
import { bestTarget, moneyRooms, moneyStep, planMoney } from './money.mjs'

let seed = 1
const random = () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296
const pick = (list) => list[Math.floor(random() * list.length)]

function lose(board, share = 0.11) {
  let b = board
  for (let k = Math.max(1, Math.round(board.filter(Boolean).length * share)); k > 0; k--) {
    const active = reachable(b)
    const mine = (i) => i !== 76 && b[i] && b[i].id !== 'architect'
    const loose = [...new Set([...looseTiles(b, active), ...b.flatMap((c, i) => (c && !active.has(i) ? [i] : []))])].filter(mine)
    const all = loose.length ? loose : b.flatMap((_, i) => (mine(i) ? [i] : []))
    if (!all.length) break
    const i = pick(all)
    const next = b.slice()
    next[i] = loose.length ? null : { ...tile('path'), converted: true }
    b = adjustTiers(b, next, 3)
  }
  return b
}
function hand(board) {
  const cards = []
  while (cards.length < 6) {
    if (random() < pathShare) cards.push(tile('path', 1, pick(paths)))
    else {
      const id = pick(offered.filter((x) => x !== 'path'))
      if (id !== 'sacrifice' || ![...board, ...cards].some((c) => c?.id === 'sacrifice')) cards.push(tile(id))
    }
  }
  return cards
}
function game(id) {
  let board = initial().board.slice()
  let boss
  do boss = Math.floor(random() * 81)
  while ([76, 67, 75, 77, 4].includes(boss))
  board[boss] = tile('architect')
  for (let run = 1; run <= 60; run++) {
    const layout = bestTarget(board, id)
    const state = { ...initial(), board, hand: hand(board), phase: 'review', sacrifice: board.some((c) => c?.id === 'sacrifice'), custom: !!layout, layout: layout ? encodeLayout(layout) : '', smithies: id === 'smithy' }
    const plan = id === 'smithy' ? planTurn(state) : planMoney(state, id, 3)
    if (moneyStep(plan.board, id, null).done) return run
    board = lose(plan.board)
  }
  return 61
}
const [, , which = 'all', games = '300', share = 1 / 3] = process.argv
const pathShare = Number(share)
for (const id of which === 'all' ? moneyRooms : which.split(',')) {
  const runs = Array.from({ length: Number(games) }, () => game(id)).sort((a, b) => a - b)
  console.log(id, 'half by run', runs[runs.length >> 1], '· 9 in 10 by run', runs[Math.floor(runs.length * 0.9)], '· never in 60:', runs.filter((n) => n > 60).length, 'of', games)
}
