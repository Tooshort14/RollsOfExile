// The Temple page of Rolls of Exile: keeps the temple, takes the player's clicks and says what to show, as plain data that poe2_temple.py draws.
// Made from app.mjs and capture.mjs of Temple Solver (HonorCodes), Mozilla Public License 2.0. The planning itself is theirs, unchanged (solver/).
import { companions, bossRoute, doorsNeed, waitsForAtziri } from './solver/rush.mjs'
import { architect, canMark, canUseConsole, newEncounter, pool, planEncounter } from './solver/encounters.mjs'
import { chamber, holdsCard } from './solver/sacrifice.mjs'
import { rooms, restricted, offered, medallionRooms } from './solver/rooms.mjs'
import { encodeLayout, isMatch, layoutGuide, layoutOf, layoutStatus, layoutTurns, roomsIn } from './solver/target.mjs'
import { advise, clearAdvice, finishTurn, lootRooms } from './solver/visits.mjs'
import { clearRebuilt, linked, matchExits, rebuild } from './solver/connections.mjs'
import { decodeLayout, vaultLimit } from './solver/blueprint.mjs'
import { snakeEstimate, snakeGuide } from './solver/snake-plan.mjs'
import { storedTile } from './solver/capture-state.mjs'
import { printOf, understand } from './solver/capture-story.mjs'
import {
  amendRun, applyEncounter, beginRun, canRecordExposedRun, canTakeAlong, completeRun, demo, editTile, endsTurnAtConsole, finishRun, initial, leaveBoss,
  medallions, medallionUse, meetsArchitect, minimum, mostModifiers, notOffered, planTurn, recordExposedRun, recordRoomMedallion, refuse, restore,
  restoreRunTile, roomMedallions, runLayout, skipFight, unsureMoves, waystoneSettings,
} from './solver/state.mjs'
import {
  afterRun, atlasRules, atziriDoor, chestRarity, coord, defaultFarm, device, disconnected, displayedTotals, forecast, labels, pace, paths, reachable,
  recoveryPlan, royalAtRisk, sealedLab, tile,
} from './solver/engine.mjs'
import { exitNames, fullName, gameName, kindName, medalHelp, medalName, medalTitle, roman } from './names.mjs'
import { learn, read } from './reader.mjs'
import { settings } from './fast.mjs'
import { bestTarget, moneyRooms, moneyStep, planMoney } from './money.mjs'

let state = initial()
let more = { money: '', hand: false } // what their planner doesn't know: the currency room the player goes for; whether he clicks his temple in by hand
let undo = []
let redo = []
let plan = null
let future = null
let projection = null
let view = 'plan'
let brush = null
let runTool = null
let dialog = null // what the right side asks right now, instead of the turn
let editing = null
let heard = null
let notice = ''
let reading = null // a picture with spots to ask about
let geometry = null

const some = (n, word) => `${n} ${word}${n === 1 ? '' : 's'}`
const list = (words) => [words.slice(0, -1).join(', '), words.at(-1)].filter(Boolean).join(' and ')
const places = (tiles) => list(tiles.map(coord))
const card = ({ id, mask }) => (id === 'path' ? { id, mask } : { id })
const room = (i, board) => `${gameName(board[i])} · ${coord(i)}`
const percent = (n) => (n > 0 ? '+' : '') + Number(n.toFixed(1)) + '%'

// ---- the parts the right side is made of ----
const title = (text) => ({ k: 'title', text })
const head = (text, tip = '') => ({ k: 'head', text, tip })
const text = (words, tip = '', tone = '') => ({ k: 'text', text: words, tip, tone })
const quiet = (words, tip = '') => text(words, tip, 'quiet')
const strong = (words, tip = '', tone = 'strong') => text(words, tip, tone)
const buttons = (...items) => ({ k: 'buttons', items: items.filter(Boolean) })
const button = (words, act, style = '', off = false) => ({ text: words, act, style, off })
const chips = (items) => ({ k: 'chips', items })
const rows = (items) => ({ k: 'rows', items })
const picker = (ids, act, count = () => 0) => ({
  k: 'cards',
  items: ids.map((id) => ({
    id,
    text: id === 'path' ? 'Path' : id === 'sacrificial' ? 'Sacrifice Room' : gameName(tile(id, minimum(id))),
    sub: kindName(id),
    act: act + ':' + id,
    tip: rooms[id].description,
    count: count(id),
  })),
})
const exitsPicker = (act, current, only = () => true) => ({
  k: 'paths',
  items: paths.filter(only).map((mask) => ({ mask, act: act + ':' + mask, on: mask === current, tip: exitNames(mask) })),
})
const tierPicker = (c, act) => ({
  k: 'choice',
  text: 'Tier',
  items: [1, 2, 3, 4].filter((t) => t >= minimum(c.id) && t <= rooms[c.id].max).map((t) => ({ text: roman[t], act: act + ':' + t, on: t === c.t })),
})
const order = ['garrison', 'commander', 'armoury', 'smithy', 'spymaster', 'golem', 'generator', 'synth', 'surgeon', 'alchemy', 'thaumaturge', 'corruption', 'sacrifice', 'vault']
const normal = ['path', ...order.slice(0, 5), 'legion', 'transcendent', ...order.slice(5)]
const everything = [...normal, 'architect', ...restricted]

// ---- changing something ----
const strategy = () => (more.money ? 'money' : state.rush ? 'rush' : state.smithies ? 'smithies' : state.custom ? 'custom' : 'farm')
const needsLayout = () => strategy() === 'custom' && !state.layout
const rules = () => atlasRules(state)
const adjusting = () => (state.run?.step === 'update' && !state.encounter ? runLayout(state) : null)
const locked = () => state.phase !== 'setup' && !adjusting()

function fresh(nextPlan = null) {
  view = 'plan'
  plan = nextPlan
  future = projection = null
}
function change(patch, nextPlan = null) {
  if (!patch.run || patch.run.step !== state.run?.step) runTool = null
  undo.push({ state, more })
  if (undo.length > 80) undo.shift()
  redo = []
  state = { ...state, ...patch }
  if (state.phase !== 'review') state.skipReroll = false
  else state.solved = true
  fresh(nextPlan)
}
function step(from, to) {
  if (!from.length) return
  to.push({ state, more })
  ;({ state, more } = from.pop())
  brush = runTool = dialog = reading = heard = null
  fresh()
}
function predict(used = []) {
  const architectDefeated = fightsArchitect(plan.board)
  return { ...afterRun(plan.board, { ...rules(), architectDefeated, used }), used, architectDefeated }
}
function solve() {
  if (more.money) aim()
  if (state.phase !== 'review' || needsLayout()) return
  if (plan) return void (projection ??= predict())
  plan = more.money && more.money !== 'smithy' ? planMoney(state, more.money, rules().cap) : planTurn(state)
  if (!plan) {
    state = { ...state, layout: '' }
    notice = 'That layout can’t be built in the game. Paste another one.'
    return
  }
  projection = predict()
}
// the goal "a currency room": a small layout of its own every turn, around what stands already
function aim() {
  const layout = bestTarget(state.board, more.money)
  const wanted = { custom: !!layout, rush: false, smithies: more.money === 'smithy', layout: layout ? encodeLayout(layout) : '' }
  if (Object.entries(wanted).every(([k, v]) => state[k] === v)) return
  state = { ...state, ...wanted }
  plan = future = projection = null
}
function lookAhead() {
  if (future || !plan) return
  future = planTurn({
    ...state, board: plan.board, inventory: medallionUse(state, plan).inventory, hand: null, used: projection.used, architectDefeated: projection.architectDefeated,
  })
}
function advice() {
  if (state.encounter) return null
  if (state.run) return advise(state, { board: adjusting()?.board ?? state.board, spend: [], settled: !!adjusting() }, state.board)
  return state.phase === 'review' && plan ? advise(state, plan) : null
}
function shownBoard() {
  const now = adjusting()
  if (now) return now.board
  if (state.encounter?.review && plan) return plan.board
  if (!plan || state.phase !== 'review' || view === 'current') return state.board
  if (view === 'after') return projection.board
  return view === 'goal' && future ? future.board : plan.board
}

// ---- what to say about bosses and the way there ----
function fightsArchitect(board) {
  const { step: next } = beginRun(board, state)
  if (next === 'update' || skipFight(board, state, next)) return false
  return next === 'architect' || architectToo(board)
}
const architectToo = (board) =>
  !state.consoleUsed && meetsArchitect(board) && !skipFight(board, { ...state, run: { atziri: true } }, 'architect')
const lockedDoor = 'The Architect and Royal Access open once half of the temple’s rooms are done. Paths don’t count, and rooms behind those doors can’t be reached before.'
const freeSecond = 'Two bosses in one run cost no more rooms than one.'

function routeText(route, board) {
  if (route.stage === 'missing') return 'Mark the Architect: click his tile on the board.'
  if (!route.tiles.length) return 'The way is blocked. Check your board against the game.'
  if (route.detour) return 'No single card closes this gap. Build around it.'
  const at = coord(route.target)
  const others = companions(board).along.map((i) => ` and ${gameName(board[i])} at ${coord(i)}`).join('')
  if (route.stage === 'architect')
    return route.ready ? `Defeat the Architect at ${at}. Then select a card on his console and press the key.` : `Connect the Architect at ${at}. The temple has to be level 75 or higher.`
  if (!route.ready) {
    const reached = reachable(board).has(atziriDoor)
    const need = doorsNeed(board, reached ? 1 : 2)
    const missing = need > 1 ? 'more rooms' : 'a room'
    if (reached) return need ? `E1 is connected. Place ${missing} before you connect Royal Access at ${at}.` : `E1 is connected. Royal Access at ${at}${others ? others + ' are next.' : ' is next.'}`
    if (route.target === atziriDoor) return `Connect Royal Access at E1${others}.`
    return `Don’t connect Royal Access at ${at} until you can reach E1${others}${need ? ` and have ${missing}.` : '.'}`
  }
  return `Complete the ritual at ${at}${route.target === atziriDoor ? '. Defeat Atziri.' : '. Go in at E1 and defeat Atziri.'}${architectToo(board) ? ` Then take the Architect at ${coord(architect(board))} too.` : ''}`
}
function rushNote(board) {
  if (royalAtRisk(board))
    return [
      strong('Don’t open the temple yet. Connect Atziri’s door at E1 first.', 'You could lose Royal Access without getting to fight her.', 'bad'),
      canRecordExposedRun(state) && buttons(button('I already ran it', 'exposedRun', 'small')),
    ]
  const route = bossRoute(board)
  if (route.stage === 'atziri' && route.ready && skipFight(board, state, 'atziri')) return skipAtziri(board)
  const need = route.ready ? doorsNeed(board) : 0
  if (need) {
    const missing = need > 1 ? 'more rooms' : 'a room'
    return route.stage === 'architect'
      ? [strong(`Connect ${missing} to open the Architect’s door. He stays locked this run.`, lockedDoor)]
      : [strong(`Connect ${missing} before you open the temple. Royal Access stays locked, and you could lose it.`, lockedDoor, 'bad')]
  }
  return [strong(routeText(route, board)), route.stage === 'atziri' && route.ready && quiet('Use Atziri’s Medallion to open her vault.')]
}
function skipAtziri(board) {
  const both = architectToo(board)
  return [strong(both ? 'Skip both bosses' : 'Skip Atziri', 'Killing Atziri can cost you more rooms. Royal Access usually goes even if you skip the fight.' + (both ? ` If you do fight her, take the Architect too. ${freeSecond}` : ''))]
}
function architectAdvice(board) {
  if (state.rush || beginRun(board, state).step !== 'architect') return []
  const at = coord(architect(board))
  if (doorsNeed(board)) return [strong(`The Architect’s door is locked · ${at}`, lockedDoor + ' Connect more in front of him to fight.')]
  const skip = skipFight(board, state, 'architect')
  const why = skip
    ? 'The fight costs about three times as many rooms as a normal run.'
    : layoutOf(state)
      ? 'His door opens once half of the rooms are done. He has to move for your layout. Expect to lose more rooms when the temple closes.'
      : 'His door opens once half of the rooms are done. He gives you new reward cards. Expect to lose more rooms when the temple closes.'
  return [strong(`${skip ? 'Skip' : 'Fight'} the Architect · ${at}`, why), !skip && quiet('Afterwards select a card on his console and press the key.')]
}
function timeText(board, ahead) {
  if (strategy() === 'custom') {
    const turns = layoutTurns(board, state)
    return turns ? [quiet(`About ${some(turns, 'more turn')} to finish your layout`, 'From how many of its tiles stayed after your last runs. An estimate: cards and losses change it.')] : []
  }
  if (more.money) return []
  const estimate = snakeEstimate(board, state, ahead)
  if (!estimate) return []
  const { status, low, high, remaining } = estimate
  if (status === 'complete') return [quiet('The Snake is complete.')]
  if (status === 'missing') return [quiet('Mark the Architect on the board to get an estimate of the turns left.')]
  if (status !== 'building') return []
  return [quiet(`Turns to finish the Snake: about ${low} to ${high} (estimate)`, `${some(remaining, 'more placement')} on the chain to the Architect. The range comes from simulated runs of Temple Solver. Cards and losses can delay you.`)]
}
function chainText(board, inventory = state.inventory) {
  if (state.rush || state.smithies || more.money) return []
  const target = layoutOf(state)
  const next = target ? layoutGuide(board, target) : snakeGuide(board, { ...state, inventory })
  return [next && strong(next.label, next.detail), ...timeText(board)]
}
function crowdedText() {
  const { action, paths: loose } = recoveryPlan(state.board, state.farm, rules()) ?? {}
  if (action === 'crowded' && strategy() === 'farm' && !state.snake)
    return [strong(`${loose} Paths in the way? Turn the Snake on.`, 'The Snake builds around Paths. Without it a crowded temple has few places left for new rooms.'), buttons(button('Turn the Snake on', 'snakeOn', 'small'))]
  if (action === 'crowded') return [strong(`${loose} Paths in the way? Keep building.`, 'Every run takes some of the loose Paths. Fighting bosses to make space costs more than it brings.')]
  if (action === 'blocked') return [strong('Run for space. No room fits: look what goes when you close the temple.')]
  if (!layoutOf(state) && action === 'full') return [strong('Keep what you have. Skip the bosses, and look what goes after a normal run.')]
  return []
}

// ---- the rooms to run ----
const vaultNames = { reward: 'Kishara’s Vault', gems: 'Vault of Reverence' }
const rarityLimit = () => vaultLimit({ ...rules(), layout: layoutOf(state) })
const roomChips = (board, tiles, label = (i) => room(i, board), tip = () => '') =>
  chips(tiles.map((i) => ({ text: label(i), card: card(board[i]), act: 'inspect:' + i, tip: tip(i) })))
function loot(board, tiles, words, tip) {
  if (!tiles.length) return []
  const label = (i) => (board[i].id === 'smithy' ? (board[i].t === 3 ? 'Infuser' : 'Infusers and boss') : (vaultNames[board[i].id] ?? gameName(board[i]))) + ' · ' + coord(i)
  return [head(words, tip), roomChips(board, tiles, label)]
}
function visits(board, now) {
  const { loot: here, beyond } = lootRooms(state, board)
  const clearing = now?.clearing && board === (state.run ? state.board : plan?.board) ? now.clearing : clearAdvice(state, board)
  const short = now?.rooms ? now : null
  const labs = [...reachable(board)].filter((i) => sealedLab(board[i]) && more.money !== 'alchemy')
  const crossing = labs.filter((i) => short?.rooms.some((r) => r.i === i))
  const out = []
  if (labs.length)
    out.push(
      text(`Alchemy Lab at ${places(crossing.length ? crossing : labs)}: ${crossing.length ? 'its doors can lock on this way.' : 'skip it, its doors can lock.'} Using or taking the Soul Core Infuser can turn it into a Path.`, '', 'warn'),
    )
  if (!short && !state.run?.atziri && !state.run?.architectDefeated && clearing.clear)
    out.push(strong(labs.length ? 'Clear everything you can reach without the Lab.' : 'Clear every room.'), quiet(why(clearing.reason)))
  if (short) {
    if (!short.rooms.length) {
      if (!short.boss && !state.run) out.push(strong('Nothing is worth running.'), quiet('Go in, leave and close the temple. Your next cards come either way.'))
    } else {
      const boss = short.boss
      out.push(
        head(
          boss ? `Run these to reach ${boss === 'atziri' ? 'Atziri' : 'the Architect'}` : 'Worth running',
          boss ? 'The door opens once half of the temple’s rooms are done. These are enough.' : `In walking order. ${why(clearing.reason)} Your next cards come either way.`,
        ),
        chips(short.rooms.map(({ i, reason, small }, n) => ({ text: `${n + 1}  ${small ? coord(i) : room(i, board)}`, card: card(board[i]), act: 'inspect:' + i, tip: reason }))),
      )
    }
    out.push(...loot(board, short.behind, 'Loot behind Royal Access', 'After the ritual, before you fight Atziri. These rooms usually go when you leave, even unopened.'))
  } else
    out.push(
      ...loot(board, here, 'Loot this run', here.some((i) => board[i].id === 'smithy')
        ? 'Take the Vaal Infusers from the forges to sell. Kill tier IV Smithy bosses for more. Loot vaults before a temple boss.'
        : 'Loot these before the boss. Connected reward rooms usually go when you leave, even unopened.'),
    )
  out.push(...loot(board, beyond, 'Behind the Architect', 'If the way out stays shut, you have to kill the Architect to get there. That costs more rooms.'))
  return out
}
function leaveAlone(board, spare = []) {
  const groups = new Map()
  for (const i of reachable(board)) {
    const name = device(board[i])
    if (!name || sealedLab(board[i]) || board[i].locked || spare.some((m) => m.i === i)) continue
    if (more.money && board[i].id === more.money && board[i].t >= 3) continue
    groups.set(name, [...(groups.get(name) ?? []), i])
  }
  if (!groups.size) return []
  return [
    head('Leave alone to keep the room', 'Clear the room, but don’t use what stands in it: that costs you the room. You can still lose it at random.'),
    rows([...groups].map(([name, tiles]) => ({ left: name === 'central vault' ? 'The vault in the middle' : name, right: tiles.map(coord).join(' · ') }))),
  ]
}
function wishList(now) {
  if (!now?.wishes?.length) return []
  return [
    head('Look for', 'The medallions that would help you most, best first. They drop once you’ve defeated the Architect for the first time.'),
    chips(
      now.wishes.map(({ item, reason, except }) => ({
        text: item === 'add' ? 'Uromoti’s Medallion: any ' + (except?.length ? 'but ' + except.map((id) => gameName(tile(id, minimum(id)))).join(' or ') : 'room') : medalTitle(item),
        medal: item, tip: reason === 'No help in Rush' ? 'No help on the way to the boss' : reason,
      })),
    ),
  ]
}
function throwAway(now, act) {
  const groups = new Map()
  for (const m of now?.discards ?? []) groups.set(m.item, [...(groups.get(m.item) ?? []), m])
  return [...groups].map(([item, copies]) => ({
    k: 'step', medal: item, text: `Discard ${medalTitle(item)}${copies.length > 1 ? ' ×' + copies.length : ''}`, sub: copies.at(-1).reason, act: act + ':' + copies.at(-1).n, tone: 'quiet',
  }))
}

// ---- this turn ----
function outside(i, c) {
  const target = layoutOf(state)
  return !!target && !isMatch(target[i], c)
}
function placement(m, n, c, note = '') {
  const after = plan.board[m.i]
  const turned = after && c.id !== 'path' && after.id !== c.id ? `Becomes ${gameName(after)}` : ''
  const spare = !m.side && !more.money && outside(m.i, c)
  return {
    k: 'step', n: n + 1, card: card(c), text: c.id === 'path' ? 'Path' : gameName(c), at: coord(m.i), act: m.spare ? 'cut' : 'inspect:' + m.i,
    sub: [
      c.source ? 'Use Uromoti’s Medallion to place it' : c.id === 'path' ? exitNames(c.mask) : kindName(c.id),
      turned, m.spare ? 'Only to sacrifice it' : spare ? (c.id === 'path' ? 'For now' : 'Spare room') : '', note,
    ].filter(Boolean).join(' · '),
  }
}
function chamberUpgrade() {
  const altar = chamber(plan.board)
  const t = plan.board[altar].t
  const paid = plan.spend.some(({ n, i }) => i === altar && state.inventory[n] === 'upgrade')
  return t - Number(paid) > (state.board[altar]?.t ?? 1) ? t - Number(paid) : null
}
function sacrificeStep() {
  if (plan.sacrifice) {
    const { i, card: c } = plan.sacrifice
    const t = chamberUpgrade()
    return [{ k: 'step', card: { id: 'sacrificial' }, text: `Sacrifice ${gameName(c)}`, sub: 'Sacrifice Room card' + (t ? ` · Altar ${roman[t - 1]} to ${roman[t]}` : ''), at: coord(i), act: 'cut', tone: 'bad' }]
  }
  if (!state.sacrifice && !holdsCard(state, plan.board)) return []
  return plan.reroll
    ? [{ k: 'step', card: { id: 'sacrificial' }, text: 'Keep the Sacrifice Room card for now', sub: 'Reroll first. The next plan says what to do with it.', tone: 'quiet' }]
    : [{ k: 'step', card: { id: 'sacrificial' }, text: 'Leave the Sacrifice Room card unused', sub: 'There is no useful sacrifice. Unused cards go when you open the temple.', tone: 'quiet' }]
}
function spendSteps() {
  return plan.spend
    .filter(({ n }) => !state.inventory[n].startsWith('add:'))
    .map(({ n, i }) => {
      const item = state.inventory[n]
      const c = plan.board[i]
      return item === 'upgrade'
        ? { k: 'step', medal: item, text: `Upgrade ${gameName({ ...c, t: c.t - 1 })}`, sub: `${medalName(item)} · tier ${roman[c.t - 1]} to ${roman[c.t]}`, at: coord(i), act: 'inspect:' + i }
        : { k: 'step', medal: item, text: `Protect ${gameName(c)}`, sub: medalName(item), at: coord(i), act: 'inspect:' + i }
    })
}
const savedReasons = {
  waystone: () => (plan.reroll ? 'wait for the new cards' : 'use it when a modifier runs out'),
  upgrade: () => (more.money && more.money !== 'smithy' ? 'save it for the currency room' : state.rush ? 'no help for the way to Atziri' : plan.reroll ? 'wait for the new cards' : 'no upgrade that helps right now'),
  lock: () => (plan.reroll ? 'wait for the new cards' : state.rush ? 'save it for the end of your road' : 'save it for a valuable room'),
  reroll: () => (state.skipReroll ? 'skipped this time' : plan.reroll ? 'look at the next cards' : !plan.skipped.length ? 'no cards left to reroll' : plan.route?.ready ? 'the way to the boss is open' : 'wait for a better moment'),
  add: () => (plan.route ? 'no shorter way with it' : layoutOf(state) ? 'save it for your layout' : 'save it for your temple'),
  extra: () => 'save it for a fight with the Architect',
  reward: () => 'save it for one of the Architect’s rooms',
}
function details(saved) {
  const now = displayedTotals(plan.board, undefined, rules())
  const old = displayedTotals(state.board, undefined, rules())
  const gains = Object.keys(labels).filter((k) => Math.abs((now[k] || 0) - (old[k] || 0)) > 0.049)
  const unused = plan.skipped.map((i) => fullName(state.hand[i]))
  const kept = [...new Set(saved)].map((k) => ({ left: medalTitle(k) + (saved.filter((x) => x === k).length > 1 ? ` ×${saved.filter((x) => x === k).length}` : ''), right: savedReasons[k.split(':')[0]]() }))
  return [
    gains.length && head('What it changes (estimate)'),
    gains.length && rows(gains.map((k) => ({ left: labels[k], right: percent((now[k] || 0) - (old[k] || 0)), tone: (now[k] || 0) < (old[k] || 0) ? 'bad' : 'good' }))),
    unused.length && head(plan.reroll ? 'Cards to reroll' : 'Cards you leave'),
    unused.length && quiet(unused.join(', ')),
    kept.length && head('Keep these medallions'),
    kept.length && rows(kept),
  ]
}
function turnPanel() {
  if (!plan) return [title('This turn'), quiet('No plan.')]
  if (view === 'after') return afterPanel()
  if (view === 'goal') return futurePanel()
  if (view === 'current') return [title('Your temple now'), quiet('Before this turn.'), ...timeText(state.board)]
  if (state.rush && !plan.route.tiles.length) return [title(`Turn ${state.turn}`), ...rushNote(state.board), buttons(button('Change the board', 'edit', 'main'))]
  const unsure = unsureMoves(state, plan)
  const now = advice()
  const { left, inventory: keep, added } = medallionUse(state, plan)
  const risky = royalAtRisk(plan.board)
  const reroll = plan.reroll
  if (risky && !reroll) return [title(`Turn ${state.turn}`), ...rushNote(plan.board), buttons(button('Cards', 'back'), button('Change the board', 'edit', 'main'))]
  const steps = (after) =>
    plan.moves.flatMap((m, n) => {
      if (!!m.after !== after) return []
      const prior = plan.moves[n - 1]
      const starts = !prior || !!prior.after !== after || !!prior.side !== !!m.side
      const words = m.side ? 'Place these to take the losses' : after ? 'After the sacrifice' : 'Place in this order'
      const tip = m.side ? `Loose ends go first when the temple closes. With these around, ${state.rush ? 'your road stays' : 'the rooms you want stay longer'}.` : ''
      return [starts && !m.spare && head(words, tip), placement(m, n, plan.cards[m.index], state.rush && unsure.includes(m.i) ? 'Check that it lights up green' : '')]
    })
  const spend = spendSteps()
  const actions = roomMedallions(state, plan)
  const medals = [
    added && { k: 'step', medal: 'waystone', text: `Use Zantipi’s Medallion${added > 1 ? ' ×' + added : ''}`, sub: `Waystone modifiers ${state.waystones.active} to ${state.waystones.active + added}. Harder monsters, more loot.`, act: 'waystones' },
    added && buttons(button('Too hard?', 'tooHard', 'small')),
    ...actions.map(({ item, i }) => ({
      k: 'step', medal: item, text: item === 'extra' ? 'Estazunti’s Medallion on the Architect' : `Hayoxi’s Medallion on ${gameName(plan.board[i])}`,
      sub: 'Before you open the temple' + (item === 'reward' ? '. Then click here and say what came.' : ''), at: coord(i), act: (item === 'extra' ? 'inspect:' : 'applyRoom:') + i,
    })),
    ...throwAway(now, 'spare'),
  ].filter(Boolean)
  const spoken = new Set([...actions, ...now.discards].map(({ n }) => n))
  const saved = left.filter(({ n }) => !spoken.has(n)).map(({ item }) => item)
  const hasMoves = plan.moves.length > 0 || !!plan.sacrifice
  const shut = plan.route?.stage === 'atziri' && plan.route.ready && doorsNeed(plan.board) > 0
  const begun = state.turnStart !== null
  const skip = !hasMoves && !begun && !reroll && !shut && (state.hand.length || state.rush)
  const over = begun && !hasMoves && !spend.length && !medals.length && !reroll && !skip && !shut
  const boss = !!plan.route || (plan.board.some((c) => c?.id === 'access') && bossRoute(plan.board).ready)
  const fight = !boss && !reroll ? architectAdvice(plan.board).filter(Boolean) : []
  const last = boss && !reroll ? rushNote(plan.board) : reroll ? [] : fight.length ? [...fight, ...timeText(plan.board)] : chainText(plan.board, keep).filter(Boolean)
  return [
    title(`Turn ${state.turn}`),
    ...(reroll ? [] : rushDone()),
    ...(more.money ? moneyText(plan.board) : []),
    ...steps(false),
    unsure.length && head('Does the game refuse one of these? Click it', 'When a run hits a road tile you still need, the game rebuilds it. It still connects, but takes no new Paths. Click the tile that didn’t work for a new plan.'),
    unsure.length && chips(unsure.map((i) => ({ text: coord(i), act: 'refused:' + i }))),
    ...sacrificeStep(),
    ...steps(true),
    spend.length && head('Then use these medallions'),
    ...spend,
    ...medals,
    over && strong('Run the temple. Everything is in place.' + (state.hand.length ? ' The cards you have left go.' : '')),
    skip && strong('Skip this hand.'),
    skip && quiet('Hold Ctrl and click Run Temple in the game.'),
    reroll && { k: 'step', medal: 'reroll', text: `Reroll ${some(plan.skipped.length, 'card')}`, sub: 'Puhuarte’s Medallion. Place the numbered cards first, then reroll the rest: ' + plan.skipped.map((i) => gameName(state.hand[i])).join(', ') },
    ...(reroll ? [] : visits(plan.board, now)),
    ...wishList(now),
    ...(state.rush || reroll ? [] : leaveAlone(plan.board, plan.moves.filter((m) => m.side))),
    !reroll && projection.spies.length && text(`You may lose one Spymaster so that another goes up a tier: ${places(projection.spies)}`, '', 'warn'),
    ...(last.length || reroll ? last : crowdedText()),
    { k: 'fold', text: 'More about this turn', items: details(saved).filter(Boolean) },
    buttons(button('Cards', 'back'), reroll ? button('Rerolled in the game', 'reroll', 'main') : button('Done in the game', 'confirm', 'main'), reroll && button('Skip the reroll', 'skipReroll')),
  ]
}
function rushDone() {
  if (!state.rushed || !state.rush) return []
  return [
    strong('Atziri is down. Time for another goal.', 'The way to Atziri is only a road, so your temple stays small. The other goals use that road and fill your temple with rooms.'),
    buttons(button('Full temple', 'farm', 'small'), button('Smithies', 'smithies', 'small'), button('Atziri again', 'rushAgain', 'small')),
  ]
}
function afterPanel() {
  const { board, changes, spies, avoid, used, retention } = projection
  const lost = changes.map((i) => {
    const c = plan.board[i]
    return { left: `${gameName(c)} · ${coord(i)}`, right: c.id === 'architect' ? 'moves' : board[i] ? 'becomes a Path' : spies.includes(i) || (retention && restricted.includes(c.id)) ? 'at risk' : 'lost', tone: 'bad' }
  })
  return [
    title('After the run'),
    quiet('An estimate. Every run also takes other rooms at random, a boss fight takes more.'),
    lost.length ? rows(lost) : quiet('No room is certain to go, but any that isn’t locked can.'),
    avoid.length && head('What would it cost to use …'),
    avoid.length && chips(avoid.filter((i) => !plan.board[i].locked).map((i) => ({ text: `${plan.board[i].id === 'vault' ? 'The vault in the middle' : device(plan.board[i])} · ${coord(i)}`, card: card(plan.board[i]), act: 'used:' + i, on: used.includes(i) }))),
    buttons(button('Back to this turn', 'view:plan', 'main')),
  ]
}
function futurePanel() {
  lookAhead()
  const words = state.rush ? 'The way to the boss' : more.money ? 'What it builds toward' : layoutOf(state) ? 'Your layout' : 'What may come'
  if (state.rush) return [title(words), ...rushNote(plan.board), buttons(button('Back to this turn', 'view:plan', 'main'))]
  const next = future?.steps ?? []
  return [
    title(words),
    quiet(layoutOf(state) ? 'The faint tiles are still missing.' : 'Only a look ahead. It depends on the cards you draw and the rooms that stay.'),
    ...timeText(plan.board, future),
    ...next.slice(0, 8).map((m, n) => ({ k: 'step', n: n + 1, card: card(m.card), text: m.card.id === 'path' ? 'Path' : gameName(m.card), sub: m.card.id === 'path' ? exitNames(m.card.mask) : kindName(m.card.id), at: coord(m.i) })),
    next.length > 8 && quiet(`And ${next.length - 8} more.`),
    buttons(button('Back to this turn', 'view:plan', 'main')),
  ]
}

// The layout that the app itself makes for a currency room isn't one the player made.
const why = (reason) => (more.money ? reason.replace('Your custom layout is in place.', 'The rooms for your goal are in place.') : reason)

// ---- a currency room ----
function moneyText(board) {
  const name = gameName(tile(more.money, 3))
  const { done, at, have, how } = moneyStep(board, more.money, layoutOf(state))
  const now = moneyStep(state.board, more.money, layoutOf(state))
  if (more.money === 'smithy') return done ? [strong(`Take the Vaal Infuser from every ${name}. The room stays.`, how, 'good')] : [quiet(`Goal: ${name}. ${have}`, how)]
  if (done) return [strong(`The ${name} at ${at} is ready${now.done && now.at === at ? '' : ' after these steps'}. Take the currency in it.${more.money === 'alchemy' ? ' Its doors can lock while you are inside.' : ''}`, 'Using it there or taking it costs you the room, so sell it on the Currency Exchange or use it.', 'good')]
  return [quiet(`Goal: ${name}. ${have}`, how)]
}

// ---- the cards ----
function handPanel() {
  const redrawing = state.redraw > state.hand.length
  const held = new Map()
  state.hand.forEach((c, n) => {
    const key = c.id + c.mask
    held.set(key, { n, c, count: (held.get(key)?.count ?? 0) + 1 })
  })
  const items = [...held.values()].map(({ n, c, count }) => ({ text: gameName(c) + (c.id === 'path' ? ' ' + exitNames(c.mask) : '') + (count > 1 ? ` ×${count}` : ''), card: card(c), act: 'remove:' + n, x: true, tip: 'Click to take one away' }))
  if (state.sacrifice) items.push({ text: 'Sacrifice Room', card: { id: 'sacrificial' }, act: 'dropSacrifice', x: true })
  const counted = state.hand.length + Number(state.sacrifice)
  const cards = ['path', ...order].flatMap((id) => (id === 'sacrifice' && state.board.some((c) => c?.id === 'sacrifice') ? (chamber(state.board) < 0 ? [] : ['sacrificial']) : [id]))
  const count = (id) => (id === 'sacrificial' ? Number(state.sacrifice) : state.hand.filter((c) => c.id === id).length)
  const hint = state.rush ? rushNote(state.board) : royalAtRisk(state.board) || beginRun(state.board, state).step === 'atziri' ? rushNote(state.board) : crowdedText()
  return [
    title(redrawing ? 'Your new cards' : `Turn ${state.turn}: your cards`),
    quiet(redrawing ? `Click ${some(state.redraw, 'card')}, or press the key in the game.` : 'Press the key in the game with the Temple Console open. Or click every card you have, once per copy.'),
    ...(redrawing ? [] : [...rushDone(), ...hint]),
    canUseConsole(state) && reachable(state.board).has(architect(state.board)) && buttons(button(`I defeated the Architect · ${coord(architect(state.board))}`, 'trigger:console', 'small')),
    head(`Cards: ${counted}${redrawing ? ' of ' + state.redraw : ''}`),
    items.length ? chips(items) : null,
    picker(cards, 'offer', count),
    ...(redrawing ? [] : bag()),
    buttons(
      counted ? button('Clear cards', 'clear') : null,
      button('Change the board', 'edit'),
      button(redrawing ? 'Plan with these' : 'Plan this turn', 'solve', 'main', !state.redraw && !counted && !state.inventory.length && !(state.rush && bossRoute(state.board).ready)),
    ),
  ]
}
function bag() {
  const { inventory, waystones } = state
  return [
    head(`Medallions: ${inventory.length} of 6`),
    chips([
      ...inventory.map((item, n) => ({ text: medalTitle(item), medal: item, act: 'removeMed:' + n, x: true, tip: medalHelp[item.split(':')[0]] + ' Click to take it away.' })),
      { text: 'Add a medallion …', act: 'medals' },
      ...(waystones.active || inventory.includes('waystone') ? [{ text: `Waystone modifiers: ${waystones.active} of 8`, medal: 'waystone', act: 'waystones' }] : []),
    ]),
  ]
}

// ---- the first time, and matching the board by hand ----
function setupPanel() {
  const empty = state.board.filter(Boolean).length < 2 && state.turn === 1
  if (empty && !more.hand)
    return [
      title('Show the app your temple'),
      text('1. Open the Temple Console in the game.'),
      text('2. Select a Path card if you have one. Then the app also sees which Paths still take new ones.'),
      text('3. Press {key}.'),
      quiet('The app reads your board, your cards and your medallions from the screen and plans the turn. It never clicks in the game.'),
      buttons(button('Try an example', 'load:demo'), button('Click it in by hand', 'byHand')),
    ]
  const marked = architect(state.board) >= 0
  return [
    title(state.turn > 1 ? 'Change your temple' : 'Your temple'),
    quiet(brush ? (brush.id === 'erase' ? 'Click the tiles to clear.' : `Click the tiles for ${fullName(brush)}.`) : 'Choose a room below and click its tiles. Click a tile to change it, right-click to clear it.'),
    buttons(button(marked ? 'Move the Architect' : 'Place the Architect', 'brush:architect', brush?.id === 'architect' ? 'on' : ''), button('Clear tiles', 'erase', brush?.id === 'erase' ? 'on' : '')),
    brush && brush.id !== 'erase' && rooms[brush.id].max > 1 && tierPicker(brush, 'tier'),
    picker([...normal, ...restricted], 'brush', (id) => Number(brush?.id === id)),
    buttons(button('That’s my temple', 'lock', 'main')),
  ]
}

// ---- during and after a run ----
function bossPanel() {
  const atziri = state.run.step === 'atziri'
  const skip = skipFight(state.board, state, state.run.step)
  const second = atziri ? state.run.architectDefeated : state.run.atziri
  const beaten = atziri ? 'defeated' : 'trigger:console'
  const name = atziri ? 'Atziri' : 'the Architect'
  const at = atziri ? state.board.findIndex((c) => c?.id === 'access') : architect(state.board)
  const now = advice()
  return [
    title(atziri ? `Atziri: ritual at ${coord(at)}, then E1` : `The Architect at ${coord(at)}`),
    ...visits(state.board, now),
    ...(state.rush ? [] : leaveAlone(state.board)),
    ...(second
      ? [strong(atziri ? 'Take Atziri too' : skip ? 'Leave the Architect alive' : 'Take the Architect too', skip && !atziri ? 'Your temple is built around the place where he stands. If you defeat him, he moves.' : freeSecond)]
      : state.rush ? rushNote(state.board) : atziri ? (skip ? skipAtziri(state.board) : []) : architectAdvice(state.board)),
    ...wishList(now),
    ...throwAway(now, 'discard'),
    quiet('Or just press the key with your next cards: the app works out what happened.'),
    buttons(button(skip ? 'I skipped the fight' : `I defeated ${name}`, skip ? 'skipBoss' : beaten, 'main'), button(skip ? `I defeated ${name}` : 'I skipped the fight', skip ? beaten : 'skipBoss')),
    atziri && architectToo(state.board) && buttons(button(`I defeated the Architect · ${coord(architect(state.board))}`, 'trigger:console')),
  ]
}
const toolNow = (now) => runTool ?? (now.needsArchitect ? 'move' : 'remove')
function updatePanel() {
  const now = adjusting()
  const { changes, needsArchitect, board, original } = now
  const tool = toolNow(now)
  const say = {
    move: 'Click the Architect’s tile, even if he stayed.',
    remove: 'Click the rooms you lost. Click one again if it stayed.',
    path: 'Click a tile that is a Path now and choose its exits.',
    change: 'Click a tile to change its room or tier.',
  }
  const edited = Object.keys(state.run.edits).length > 0
  const boss = architect(state.board)
  const list = changes.filter((i) => !((original[i] ?? board[i]).id === 'architect' && state.run.architectDefeated))
  return [
    title('After the run'),
    strong('Press the key with your next cards. The app sees what you lost.'),
    quiet('Or match the board by hand. ' + say[tool]),
    {
      k: 'choice', text: '',
      items: [state.run.architectDefeated && ['move', 'Architect'], ['remove', 'Lost'], ['path', 'Path'], ['change', 'Other']].filter(Boolean).map(([id, words]) => ({ text: words, act: 'runTool:' + id, on: tool === id })),
    },
    list.length && head(edited ? 'Changes' : 'Likely changes'),
    list.length && chips(list.map((i) => ({ text: `${gameName(original[i] ?? board[i])} · ${coord(i)}: ${!board[i] ? 'gone' : !original[i] ? 'new' : board[i].id === 'path' ? 'Path' : fullName(board[i])}`, card: card(original[i] ?? board[i]), act: 'restoreTile:' + i, tip: 'Click to undo this one' }))),
    ...visits(state.board, advice()),
    !state.consoleUsed && reachable(state.board).has(boss) && state.board.some((c) => c?.id === 'access') && buttons(button(`I defeated the Architect · ${coord(boss)}`, 'trigger:console')),
    buttons(
      button(changes.length ? 'Matches my temple' : 'Nothing changed', changes.length ? 'saveRun' : 'unchanged', 'main', needsArchitect),
      changes.length && !edited && !state.run.architectDefeated ? button('Nothing changed', 'unchanged') : null,
    ),
  ]
}

// ---- the Architect's console ----
function consolePanel() {
  const e = state.encounter
  if (e.review) {
    const { moves, optional, noSafeSlot } = plan
    const open = e.tiles.length - moves.length
    return [
      title('The Architect’s console'),
      moves.length ? head('Place in this order') : strong(`Leave ${open === 1 ? 'this slot' : 'these slots'} empty.`),
      ...moves.map((m, n) => ({ k: 'step', n: n + 1, card: card(m.card), text: gameName(m.card), sub: m.saved === true ? 'Saved for later' : m.saved ? `Saved until ${m.saved}% chest rarity` : '', at: coord(m.i), act: m.optional ? 'toggleReward:' + m.index : '' })),
      noSafeSlot && text('Skip Royal Access. None of these tiles are safe for it.', '', 'warn'),
      optional.length && head(moves.length ? 'Skip the rest' : 'Skip these', 'Want one anyway? Click it.'),
      optional.length && chips(optional.map(({ card: c, index, i }) => ({
        text: `${gameName(c)} · ${coord(i)}`, card: card(c), act: 'toggleReward:' + index,
        tip: c.id === 'uniques' ? 'Only for a valuable unique: look at its card' : c.id === 'access' ? 'Only if you plan to fight Atziri' : c.id === 'reward' ? `Not worth it below ${rarityLimit()}% chest rarity. Your temple has ${chestRarity(state.board, rules())}%.` : 'Click to place it anyway',
      }))),
      endsTurnAtConsole(state) && (state.hand.length || state.redraw) && text('This ends the turn and clears your cards.', '', 'warn'),
      buttons(button('Change tiles', 'reviseEvent'), button(endsTurnAtConsole(state) ? 'End the turn' : moves.length ? 'Done in the game' : 'Skip the rewards', 'applyEvent', 'main')),
    ]
  }
  const areas = { Present: 'Before Doryani', 'Below 75': 'Below level 75', '75+': 'Level 75+' }
  return [
    title('The Architect’s console'),
    strong('Select a card on his console and press the key.'),
    quiet('Or click the cards he offers, then the tiles that light up on the board.'),
    { k: 'choice', text: '', items: Object.entries(areas).map(([id, words]) => ({ text: words, act: 'area:' + id, on: id === e.area })) },
    e.area !== 'Present' && { k: 'switch', text: 'I have Secrets of the Ancients', act: 'biomes', on: e.secrets },
    head(`Offered cards: ${e.cards.length}`),
    e.cards.length ? chips(e.cards.map((c, n) => ({ text: gameName(tile(c.id)), card: card(c), act: 'dropEvent:' + n, x: true }))) : null,
    picker(pool(state.board, e), 'special', (id) => e.cards.filter((c) => c.id === id).length),
    head(`Tiles that light up: ${e.tiles.length}`),
    quiet(e.tiles.length ? places(e.tiles) : 'Click them on the board.'),
    buttons(button('Cancel', 'exitEvent'), state.run ? button('Skip the rewards', 'skipRewards') : null, button('Plan the rewards', 'solveEvent', 'main', !(e.cards.length && e.tiles.length))),
  ]
}

// ---- questions in the place of the turn ----
function ask(words, blocks) {
  dialog = { title: words, blocks: blocks.flat().filter(Boolean) }
}
const back = (...others) => buttons(button('Back', 'close'), ...others)
function inspect(i) {
  editing = i
  const b = shownBoard()
  const c = b[i]
  if (!c && plan?.sacrifice?.i === i && state.phase === 'review' && view === 'plan') return showCut()
  const open = !locked()
  if (!c) {
    if (open) return chooseRoom(i)
    const next = state.encounter || state.run ? null : layoutOf(state)?.[i]
    notice = next ? `${coord(i)}: ${gameName(tile(next, minimum(next)))} comes here` : `${coord(i)} is empty`
    return
  }
  const near = linked(b, i)
  const refusal = state.phase === 'review' && view === 'plan' && plan && !state.encounter && !state.run && unsureMoves(state, plan).includes(i)
  const saved = state.board[i]
  const pending = state.phase === 'review' && view === 'plan' && plan?.spend.some((s) => s.i === i && state.inventory[s.n] === 'upgrade')
  const waiting = restricted.includes(c.id)
    ? reachable(b).has(i)
      ? 'This room is connected. You can lose it when you leave, even if you skip it.'
      : c.id === 'reward' && !c.wanted && chestRarity(b, rules()) < rarityLimit()
        ? `Saved until ${rarityLimit()}% chest rarity. Your temple has ${chestRarity(b, rules())}%.`
        : 'Saved for later.'
    : ''
  const source = i !== 76 && !state.encounter && (adjusting()?.board ?? state.board)[i]?.id === 'path'
  ask(`${coord(i)} · ${fullName(c)}`, [
    text(c.id === 'path' ? `Exits: ${exitNames(c.mask)}` : rooms[c.id].description),
    c.id !== 'path' && Object.keys(rooms[c.id].tiers[c.t - 1] ?? {}).length > 0 && rows(Object.entries(rooms[c.id].tiers[c.t - 1]).map(([k, v]) => ({ left: labels[k], right: percent(v) }))),
    near.length && quiet('Connected to ' + places(near)),
    waiting && quiet(waiting),
    c.locked && quiet('Protected for the next run.'),
    device(c) && text(`Using the ${device(c)} can cost you this room.`, '', 'warn'),
    source && { k: 'switch', text: 'The game rebuilt it after a run', act: 'pathSource:' + i, on: !!(adjusting()?.board ?? state.board)[i].converted, tip: 'It still connects, but takes no new Paths.' },
    canTakeAlong(c) && state.rush && !state.run && !state.encounter && saved?.id === c.id && !reachable(state.board).has(i) && { k: 'switch', text: 'Take it along to Atziri', act: 'along:' + i, on: !!saved.along, tip: 'The road stays away from it until you can reach both.' },
    open && c.id === 'path' && exitsPicker('oriented', c.mask, (m) => i !== 76 || m & 4),
    open && rooms[c.id].max > 1 && tierPicker(c, 'level'),
    open && c.t > minimum(c.id) && !c.locked && { k: 'switch', text: 'Quipolatl’s Medallion is already used here', act: 'markUpgrade', on: !!c.upgraded },
    back(
      refusal && button('The game won’t take it', 'refused:' + i),
      pending && saved?.id === c.id && saved.t > minimum(saved.id) && button('Medallion already used here', 'spentUpgrade:' + i),
      open && i !== 76 && button('Clear tile', 'delete'),
      open && i !== 76 && button('Other room', 'replace'),
    ),
  ])
}
function chooseRoom(i) {
  editing = i
  ask(`What is at ${coord(i)}?`, [picker(everything, 'choose'), back()])
}
function showCut() {
  const { i, card: c } = plan.sacrifice
  const before = plan.moves.filter((m) => !m.after).length
  const t = chamberUpgrade()
  ask(`${coord(i)} · sacrifice ${gameName(c)}`, [
    text([
      before ? `Use the red card after step ${before}.` : '', 'This tile goes' + (t ? ` and your Altar of Sacrifice rises to tier ${roman[t]}.` : '.'),
      `Select the red card and check that ${coord(i)} lights up. The game also lights up the Altar itself: don’t pick it, or you lose it.`,
    ].filter(Boolean).join(' ')),
    back(button('It doesn’t light up', 'unoffered:' + i)),
  ])
}
function showMedals() {
  const full = state.inventory.length >= 6
  ask(`Medallions: ${state.inventory.length} of 6`, [
    chips(state.inventory.map((item, n) => ({ text: medalTitle(item), medal: item, act: 'removeMed:' + n, x: true }))),
    head('Add one'),
    ...Object.keys(medallions).map((k) => ({ k: 'step', medal: k, text: medalName(k), sub: medalHelp[k], act: full ? '' : 'med:' + k, tone: full ? 'quiet' : '' })),
    !state.atlasReady && { k: 'switch', text: 'I have Transcendent Progress (rooms up to tier IV)', act: 'progress', on: state.progress },
    buttons(button('Waystone modifiers', 'waystones'), button('Done', 'close', 'main')),
  ])
}
function showWaystones() {
  const number = (words, key, least, most) => ({ k: 'number', text: words, act: 'waystone:' + key, value: state.waystones[key], least, most })
  ask('Zantipi’s Medallion', [
    text('Each one adds a random Waystone modifier to your temple: harder monsters, more loot. You can have up to 8. The temple loses one every 10 runs.'),
    number('Modifiers now', 'active', 0, mostModifiers),
    number('No more than', 'limit', 0, mostModifiers),
    number('Runs until one goes', 'remaining', 1, 10),
    buttons(button('Done', 'close', 'main')),
  ])
}
function showOptions() {
  ask('Options', [
    { k: 'switch', text: 'I have all 36 points of the Temple tree', act: 'atlasReady', on: state.atlasReady, tip: 'On the Atlas. Turns on rooms up to tier IV and the tree’s bonuses.' },
    !state.atlasReady && { k: 'switch', text: 'I have Transcendent Progress (rooms up to tier IV)', act: 'progress', on: state.progress },
    !state.atlasReady && { k: 'switch', text: 'I have Royal Prerogative (the Architect’s rooms stay more often)', act: 'prerogative', on: state.prerogative },
    { k: 'switch', text: 'Full temple: build one long Snake', act: 'snake', on: state.snake, tip: 'One long chain of rooms along the edge to the Architect. Off: a wider temple with fewer Paths. Temple Solver’s simulations give the Snake about a quarter more.' },
    buttons(button('Start over', 'askReset'), button('Done', 'close', 'main')),
  ])
}
function showLayout() {
  ask('Your own layout', [
    text('Paste a layout code. It starts with TS1. You can build one on the web page of Temple Solver, or get one from another player.'),
    { k: 'input', act: 'code', value: state.layout, text: 'Use this layout' },
    { k: 'link', text: 'Build a layout on the web page', url: 'https://honorcodes.github.io/a-temple-solver/#build' },
    back(),
  ])
}

// ---- a picture of the console ----
const problems = {
  none: 'No Temple Console found on the screen. Open it in the game, so that the whole board can be seen, and press the key again.',
  small: 'The picture is too small to read.',
  unclear: 'Too many tiles are hard to read. Close tooltips and windows over the board and try again. HDR can also be the reason.',
  covered: 'Something lies over the board, or a part of it is cut off. Show the whole console, move the mouse beside it and press the key again.',
  cropped: 'The card list is cut off. Show the whole Temple Console.',
  odd: 'This doesn’t fit your temple. Show the whole console and press the key again.',
  console: 'The Architect isn’t connected on your board. Check the board, then press the key again.',
  used: 'You already used this console. Press the key again with your next cards.',
}
function received(result) {
  geometry = result.geometry ? { ...result.geometry, width: result.width, height: result.height } : null
  dialog = reading = heard = null
  if (!result.rewards) {
    if (!result.board) return problem(result.width < 700 ? 'small' : 'none')
    if (result.hand?.partial) return problem('cropped')
    if (result.uncertain.length > 15) return problem(result.width < 700 ? 'small' : 'unclear')
    // the first picture: nothing is known yet that could fill a gap, and a covered tile would count as an empty one
    if (!state.board.some((c, i) => c && i !== 76) && state.board.some((_, i) => !(i in result.board) && !result.uncertain.includes(i))) return problem('covered')
  }
  if (result.inventory?.partial) result.inventory = null
  reading = { result, print: printOf(picture(result)) }
  story()
}
function problem(key) {
  heard = { note: problems[key], tone: 'bad' }
  reading = null
}
const picture = (r, print) => ({ ...r, hand: r.hand?.items ?? null, inventory: r.inventory?.items ?? null, ...(print ? { print } : {}) })
function story() {
  const { result, print } = reading
  if (more.money) aim()
  const e0 = state.encounter // "I defeated the Architect" was clicked before the picture: an empty console, the picture is this one and not the next visit
  const from = e0 && !e0.cards.length && !e0.tiles.length && (state.run || result.rewards) ? { ...state, encounter: null } : state
  const told = understand(from, state.phase === 'review' && !state.encounter && !state.run ? plan : state.encounter?.review ? planEncounter(state) : plan, picture(result, print))
  if (told?.ask) return question(told.ask[0], told.ask.length)
  if (!told) return problem(result.rewards ? (state.consoleUsed ? 'used' : 'console') : result.board ? 'odd' : 'cropped')
  brush = null
  const changed = told.next !== state
  if (changed) change(told.next, told.plan ?? null)
  if (state.example) state = { ...state, example: false }
  heard = told.note ? { note: ours(told.note), undo: changed } : null
  const e = state.encounter
  if (e && !e.review)
    heard = { note: !e.cards.length ? 'No offered cards found. Click the ones you see.' : !e.tiles.length ? 'No lit tiles found. Select a card in the game and press the key again, or click the tiles.' : 'Check the cards and the lit tiles, then plan the rewards.', undo: changed }
  reading = null
}
// Temple Solver's own notes speak of pasting a screenshot; here the player presses a key.
const ours = (note) => note.replace('then paste your next cards', 'then press the key with your next cards').replace('Paste your new cards next', 'Press the key with your new cards next').replace('paste again without the tooltip', 'press the key again without the tooltip').replaceAll('screenshot', 'picture')
function askSpot(words, blocks) { // about a spot of a picture: the window shows what was read so far
  ask(words, blocks)
  dialog.spot = true
}
function question([key, i], left) {
  reading.ask = { key, i }
  const spot = key === 'board' ? coord(i) : key === 'hand' ? `card ${i + 1}` : `medallion ${i + 1}`
  const choices = key === 'inventory'
    ? { k: 'cards', items: [...Object.keys(medallions).filter((k) => k !== 'add'), ...medallionRooms.map((id) => 'add:' + id)].map((k) => ({ medal: k, text: medalTitle(k), sub: '', act: 'seen:' + k, tip: '' })) }
    : picker(key === 'board' ? (i === 76 ? ['path'] : everything) : ['path', ...order, 'sacrificial'], 'seen')
  askSpot(`What is at ${spot}?`, [
    quiet('The app can’t read this spot.' + (left > 1 ? ` ${left} left.` : '')),
    choices,
    buttons(button('Never mind', 'forgetPicture'), key === 'board' && button('It’s empty', 'seenNothing'), key === 'board' && state.phase !== 'setup' && button('Same as before', 'seenSame')),
  ])
}
function answered(item) {
  const { key, i } = reading.ask
  const { result } = reading
  if (key === 'board') {
    if (item === undefined) delete result.board[i]
    else {
      if (item?.id === 'path' && i !== 76 && storedTile(state, i, item).converted) item.converted = true
      result.board[i] = item
    }
    result.uncertain = result.uncertain.filter((j) => j !== i)
  } else result[key].items[i] = item
  dialog = null
  story()
}

// ---- the player's clicks ----
function assign(i, c) {
  const now = adjusting()
  const board = now?.board ?? state.board
  dialog = null
  if (c?.id === 'access' || c?.id === 'sacrifice') {
    const old = board.findIndex((t) => t?.id === c.id)
    if (old !== -1 && old !== i) return void (notice = `There is only one ${gameName(c)}, and it is at ${coord(old)}`)
  }
  if (i === 76 && !(c?.id === 'path' && c.mask & 4)) return void (notice = 'The entrance needs a Path with an exit to the southwest')
  if (c?.id === 'architect') brush = null
  if (now) {
    if (c?.id === 'architect') runTool = null
    if (c === now.original[i]) return change({ run: restoreRunTile(state, i) })
    return change({ run: amendRun(state.run, board, i, c) })
  }
  change({ board: editTile(board, i, c, rules().cap) })
}
function click(i) {
  const now = adjusting()
  if (state.encounter && !state.encounter.review) {
    const { tiles } = state.encounter
    if (!canMark(state.board, i)) return void (notice = 'Click an empty tile that lights up in the game')
    return change({ encounter: { ...state.encounter, tiles: tiles.includes(i) ? tiles.filter((j) => j !== i) : [...tiles, i] } })
  }
  editing = i
  if (now) {
    const tool = toolNow(now)
    if (tool === 'move') return now.board[i] ? void (notice = 'Click an empty tile') : assign(i, tile('architect'))
    if (tool === 'path') return choosePath('oriented', now.board[i]?.id === 'path' ? now.board[i].mask : 0)
    if (tool === 'change') return now.board[i] ? inspect(i) : chooseRoom(i)
    if (i === 76) return inspect(i)
    if (now.changes.includes(i) && !now.board[i]) return assign(i, now.original[i])
    return now.board[i] ? assign(i, null) : undefined
  }
  if (locked()) return inspect(i)
  if (brush?.id === 'erase') return assign(i, null)
  if (brush && (!state.board[i] || brush.id !== 'architect')) return assign(i, brush)
  return state.board[i] ? inspect(i) : chooseRoom(i)
}
function choosePath(act, current = 0) {
  ask(act === 'pathOffer' ? 'Which exits does the card have?' : `Path at ${editing === null ? '?' : coord(editing)}: its exits`, [exitsPicker(act, current, (m) => act !== 'oriented' || editing !== 76 || m & 4), back()])
}
function handAdd(c) {
  dialog = null
  if (c.id === 'sacrifice' && state.hand.some(({ id }) => id === c.id)) return void (notice = 'There is only one Altar of Sacrifice')
  if (state.hand.length >= 12) return void (notice = 'Take a card away first')
  const hand = [...state.hand, c]
  if (hand.length === state.redraw && (!state.rush || bossRoute(state.board).tiles.length)) return change({ hand, typed: true, phase: 'review', redraw: 0 })
  change({ hand, typed: true })
}
function goal(id) {
  if (state.encounter || state.run) return void (notice = 'Finish this run first')
  const money = id.startsWith('money') ? id.split('=')[1] || more.money || moneyRooms[0] : ''
  const patch = { rush: id === 'rush', smithies: id === 'smithies', custom: id === 'custom', rushed: false, skipReroll: false, ...(more.money ? { layout: more.own ?? '' } : {}) }
  const own = more.money ? more.own : state.layout
  change(patch)
  more = { ...more, money, own }
  if (money) aim()
  if (id === 'custom' && !state.layout) showLayout()
}
function discarded(now, n) {
  return (now?.discards ?? []).filter((m) => m.item === state.inventory[n])
}

const acts = {
  cell: (x) => click(Number(x)),
  erase: () => void (brush = brush?.id === 'erase' ? null : { id: 'erase' }),
  clearTile: (x) => (locked() || Number(x) === 76 || !shownBoard()[x] ? undefined : assign(Number(x), null)),
  close: () => void (dialog = null),
  undo: () => step(undo, redo),
  redo: () => step(redo, undo),
  view: (x) => void (view = x),
  goal,
  farm: () => goal('farm'),
  smithies: () => goal('smithies'),
  rush: () => goal('rush'),
  custom: () => goal('custom'),
  rushAgain: () => change({ rushed: false }),
  layout: showLayout,
  options: showOptions,
  code: (x) => {
    const { cells, error } = decodeLayout(x)
    if (error) return void (notice = error)
    dialog = null
    const layout = encodeLayout(cells)
    change(state.encounter || state.run ? { layout } : { custom: true, layout, rush: false, smithies: false, skipReroll: false })
    more = { ...more, money: '' }
    notice = `Following your layout of ${some(roomsIn(cells).length, 'tile')}`
  },
  byHand: () => void (more = { ...more, hand: true }),
  load: (x) => {
    brush = dialog = heard = null
    const { snake, atlasReady, progress, prerogative, rush, smithies, custom, layout } = state
    const start = x === 'demo' ? { ...demo(), phase: 'review', typed: true } : initial()
    change({ ...start, waystones: waystoneSettings({ limit: state.waystones.limit }), snake, atlasReady, progress, prerogative, rush, smithies, custom, layout, farm: defaultFarm })
    more = { ...more, hand: false }
  },
  askReset: () => ask('Start over?', [text('This clears the board, the cards and the medallions here in the app. You can undo it until you close the app.'), back(button('Start over', 'load:reset', 'main'))]),
  snake: () => {
    change({ snake: !state.snake })
    showOptions()
  },
  snakeOn: () => change({ snake: true }),
  atlasReady: () => {
    change({ atlasReady: !state.atlasReady })
    showOptions()
  },
  progress: () => {
    const medals = dialog?.title.startsWith('Medallions')
    change({ progress: !state.progress })
    medals ? showMedals() : showOptions()
  },
  prerogative: () => {
    change({ prerogative: !state.prerogative })
    showOptions()
  },
  defeated: () => change({ run: leaveBoss(state, true) }),
  skipBoss: () => change({ run: leaveBoss(state, false) }),
  runTool: (x) => void (runTool = x),
  restoreTile: (x) => assign(Number(x), adjusting().original[x]),
  saveRun: () => closeRun(false),
  unchanged: () => closeRun(true),
  edit: () => {
    more = { ...more, hand: true }
    change({ phase: 'setup', encounter: null })
  },
  lock: () => {
    if (state.board[76]?.id !== 'path' || !(state.board[76].mask & 4)) return void (notice = 'The entrance needs a Path with an exit to the southwest')
    brush = null
    change({ ...finishRun(state), phase: 'plan', sacrifice: state.sacrifice && chamber(state.board) >= 0 })
  },
  brush: (x) => {
    if (x === 'path') return choosePath('pathBrush')
    dialog = null
    brush = brush?.id === x ? null : tile(x, minimum(x))
  },
  pathBrush: (x) => {
    dialog = null
    brush = tile('path', 1, Number(x))
  },
  tier: (x) => void (brush = { ...brush, t: Number(x) }),
  trigger: (x) => {
    if (!canUseConsole(state) || state.phase !== 'plan' || architect(state.board) < 0) return
    if (!reachable(state.board).has(architect(state.board))) return void (notice = 'Connect the Architect to the entrance first')
    change({ encounter: newEncounter(x, state.atlasReady) })
  },
  inspect: (x) => inspect(Number(x)),
  markUpgrade: () => assign(editing, { ...shownBoard()[editing], upgraded: !shownBoard()[editing].upgraded }),
  spentUpgrade: (x) => {
    dialog = null
    change({ board: state.board.with(Number(x), { ...state.board[x], upgraded: true }) })
  },
  along: (x) => {
    const { along, ...c } = state.board[x]
    dialog = null
    change({ board: state.board.with(Number(x), along ? c : { ...c, along: true }), begun: null })
  },
  pathSource: (x) => {
    const c = (adjusting()?.board ?? state.board)[x]
    const next = c.converted ? clearRebuilt(c) : rebuild(c)
    if (adjusting()) return assign(Number(x), next)
    dialog = null
    change({ board: editTile(state.board, Number(x), next, rules().cap) })
  },
  refused: (x) => {
    const next = plan && refuse(state, plan, Number(x))
    if (!next) return
    dialog = null
    const rebuilt = state.board.flatMap((c, j) => (c && next.board[j]?.converted && !c.converted ? [j] : []))
    change(next)
    notice = `${places(rebuilt)} ${rebuilt.length > 1 ? 'take' : 'takes'} no new Paths. New plan.`
  },
  level: (x) => assign(editing, { ...shownBoard()[editing], t: Number(x) }),
  delete: () => assign(editing, null),
  replace: () => chooseRoom(editing),
  choose: (x) => {
    if (x === 'path') return choosePath('oriented')
    const t = minimum(x)
    if (rooms[x].max === t) return assign(editing, tile(x, t))
    ask(`${gameName(tile(x, t))} at ${coord(editing)}: its tier`, [tierPicker(tile(x, 0), 'placeTier:' + x), back()])
  },
  placeTier: (x, t) => assign(editing, tile(x, Number(t))),
  oriented: (x) => {
    const mask = Number(x)
    const now = adjusting()
    const old = (now?.board ?? state.board)[editing]
    const path = editing !== 76 && !state.encounter && old?.id === 'path' ? old : null
    assign(editing, path ? matchExits(now ? state.board : [], path, editing, mask) : tile('path', 1, mask))
  },
  cut: () => plan?.sacrifice && showCut(),
  dropSacrifice: () => change({ sacrifice: false, unoffered: [] }),
  unoffered: (x) => {
    const next = plan?.sacrifice?.i === Number(x) && notOffered(state, plan)
    if (!next) return
    dialog = null
    change(next)
    notice = `${coord(Number(x))} stays. New plan.`
  },
  offer: (x) => (x === 'sacrificial' ? change({ sacrifice: true }) : x === 'path' ? choosePath('pathOffer') : handAdd(tile(x))),
  pathOffer: (x) => handAdd(tile('path', 1, Number(x))),
  remove: (x) => change({ hand: state.hand.filter((_, n) => n !== Number(x)), typed: true }),
  clear: () => change({ hand: [], typed: true, sacrifice: false, unoffered: [] }),
  medals: showMedals,
  med: (x) => {
    if (x === 'add') return ask('Which room is written on it?', [picker(medallionRooms, 'added'), back()])
    addMedal(x)
  },
  added: (x) => addMedal('add:' + x),
  removeMed: (x) => {
    const again = dialog?.title.startsWith('Medallions')
    change({ inventory: state.inventory.filter((_, n) => n !== Number(x)) })
    if (again) showMedals()
  },
  spare: (x) => {
    const copies = discarded(advice(), Number(x))
    if (!copies.length) return
    const { item, reason } = copies.at(-1)
    ask(`Discard ${medalTitle(item)}`, [
      text(`${reason}. Discard it in the game before you open the temple. “Done in the game” takes it off your list here.`),
      back(item === 'waystone' && state.waystones.limit < mostModifiers ? button('Change the limit', 'waystones') : button('Keep it', 'keepMed:' + x)),
    ])
  },
  keepMed: (x) => {
    const copies = discarded(advice(), Number(x))
    dialog = null
    change({ kept: [...state.kept, ...copies.map(({ item }) => item)] }, plan)
  },
  discard: (x) => {
    const copies = discarded(advice(), Number(x)).map(({ n }) => n)
    if (copies.length) change({ inventory: state.inventory.filter((_, n) => !copies.includes(n)) })
  },
  applyRoom: (x) => ask(`What came at ${coord(Number(x))}?`, [picker(restricted.filter((id) => id !== 'access'), 'rewardResult:' + x), back()]),
  rewardResult: (x, id) => {
    const next = recordRoomMedallion(state, plan, Number(x), id)
    if (!next) return
    dialog = null
    change(next.patch, next.plan)
  },
  waystones: showWaystones,
  waystone: (key, n) => {
    change({ waystones: waystoneSettings({ ...state.waystones, [key]: Number(n) }) }, plan)
    showWaystones()
  },
  tooHard: () => {
    const { active } = state.waystones
    change({ waystones: { ...state.waystones, limit: active } }, plan)
    notice = `No more than ${active} from now on.`
  },
  solve: () => change({ phase: 'review', redraw: 0 }),
  used: (x) => {
    const i = Number(x)
    const { used } = projection
    future = null
    projection = predict(used.includes(i) ? used.filter((j) => j !== i) : [...used, i])
  },
  back: () => change({ phase: 'plan', redraw: 0 }),
  skipReroll: () => plan?.reroll && change({ skipReroll: true }),
  exposedRun: () => ask('Did you already run this temple?', [text('This clears your cards and keeps your medallions. Then mark what changed on your board.'), back(button('Yes, I ran it', 'recordExposed', 'main'))]),
  recordExposed: () => {
    dialog = null
    const next = recordExposedRun(state)
    if (next) change(next)
  },
  confirm: () => finish(false),
  reroll: () => finish(true),
  area: (x) => event({ area: x }),
  biomes: () => event({ secrets: !state.encounter.secrets }),
  special: (x) => {
    const e = state.encounter
    if (x === 'access' && e.cards.some((c) => c.id === x)) return void (notice = 'Only one Royal Access Chamber fits')
    if (e.cards.length >= 12) return void (notice = 'Take a card away first')
    if (pool(state.board, e).includes(x)) change({ encounter: { ...e, cards: [...e.cards, { id: x }] } })
  },
  dropEvent: (x) => change({ encounter: { ...state.encounter, cards: state.encounter.cards.filter((_, n) => n !== Number(x)) } }),
  toggleReward: (x) => {
    const i = Number(x)
    const chosen = plan.moves.filter((m) => m.optional).map((m) => m.index)
    if (chosen.includes(i)) return change({ encounter: { ...state.encounter, picks: chosen.filter((n) => n !== i) } })
    if (plan.optional.some((m) => m.index === i)) change({ encounter: { ...state.encounter, picks: [...chosen, i] } })
  },
  solveEvent: () => change({ encounter: { ...state.encounter, review: true, picks: [] } }),
  reviseEvent: () => change({ encounter: { ...state.encounter, review: false, picks: [] } }),
  applyEvent: () => change(applyEncounter(state, plan.board)),
  skipRewards: () => change(applyEncounter(state, state.board)),
  exitEvent: () => change({ encounter: null }),
  seen: (x, room2) => {
    const { key, i } = reading.ask
    if (key === 'inventory') return answered(room2 ? `${x}:${room2}` : x)
    if (x === 'path') return askSpot(`Path at ${key === 'board' ? coord(i) : 'this card'}: its exits`, [exitsPicker('seenPath', 0, (m) => key !== 'board' || i !== 76 || m & 4), buttons(button('Back', 'seenAgain'))])
    if (key === 'board' && rooms[x].max > 1) return askSpot(`${gameName(tile(x, minimum(x)))} at ${coord(i)}: its tier`, [tierPicker(tile(x, 0), 'seenTier:' + x), buttons(button('Back', 'seenAgain'))])
    answered(tile(x, minimum(x)))
  },
  seenPath: (x) => answered(tile('path', 1, Number(x))),
  seenTier: (x, t) => answered(tile(x, Number(t))),
  seenNothing: () => answered(null),
  seenSame: () => answered(undefined),
  seenAgain: () => question([reading.ask.key, reading.ask.i], 1),
  forgetPicture: () => {
    reading = dialog = null
    heard = { note: 'This picture wasn’t used. Press the key again to go on.' }
  },
}
function addMedal(k) {
  if (state.inventory.length < 6) change({ inventory: [...state.inventory, k] })
  showMedals()
}
function event(patch) {
  const e = { ...state.encounter, ...patch }
  const ids = pool(state.board, e)
  change({ encounter: { ...e, cards: e.cards.filter((c) => ids.includes(c.id)) } })
}
function closeRun(same) {
  const now = adjusting()
  if (!now || now.needsArchitect) return
  change(completeRun(state, same && now.changes.length ? now.original : now.board))
}
function finish(reroll) {
  if (!plan) return
  if (!reroll && royalAtRisk(plan.board)) return void (notice = 'Connect E1 before you run the temple')
  const next = finishTurn(state, plan)
  if (next) change(next)
}

// ---- everything the window needs to draw ----
function cells(board, now) {
  const active = reachable(board)
  const gaps = disconnected(board, active)
  const planned = !state.encounter && !state.run
  const target = planned && view !== 'goal' ? layoutOf(state) : null
  const reviewing = state.phase === 'review' && plan && !needsLayout() && planned
  const marks = state.encounter?.review ? plan.moves : reviewing && view === 'plan' ? plan.moves : reviewing && view === 'goal' ? (future?.steps ?? []) : state.run ? (now?.rooms ?? []) : []
  const route = state.rush && planned && state.phase !== 'setup' && view !== 'after' ? (reviewing && view !== 'current' ? plan.route : bossRoute(board)) : null
  const changes = adjusting()?.changes ?? []
  return board.map((c, i) => {
    const n = marks.findLastIndex((m) => m.i === i)
    const cut = !c && reviewing && view === 'plan' && plan.sacrifice?.i === i
    const lost = (reviewing && view === 'after' && projection.changes.includes(i)) || (changes.includes(i) && !c) || cut
    const next = !c && !lost && target?.[i]
    const old = adjusting()?.original[i] ?? (view === 'after' ? plan?.board[i] : null)
    return {
      ...(c ? { ...card(c), t: rooms[c.id].max > 1 ? c.t : 0, name: fullName(c) } : {}),
      ...(n >= 0 ? { n: n + 1, side: !!marks[n].side } : {}),
      ...(reviewing && view === 'plan' && plan.spend.some((s) => s.i === i && state.inventory[s.n] === 'upgrade') ? { up: true } : {}),
      ...(lost ? { lost: true, was: old ? { ...card(old), name: fullName(old) } : null } : {}),
      ...(next ? { next: { id: next, name: gameName(tile(next, minimum(next))) } } : {}),
      ...(route?.tiles.includes(i) ? { route: true } : {}),
      ...(state.encounter?.tiles.includes(i) && !state.encounter.review ? { lit: true } : {}),
      ...(gaps.includes(i) ? { gap: true } : {}),
      ...(c?.locked ? { locked: true } : {}),
      ...(c?.converted ? { rebuilt: true } : {}),
      ...(waitsForAtziri(c) && state.rush && !active.has(i) ? { along: true } : {}),
      ...(reading?.ask?.key === 'board' && reading.ask.i === i ? { asked: true } : {}),
    }
  })
}
// While the app asks about a spot of a picture: the tiles it has read, so that the player finds the one it means.
function readCells(board) {
  const { ask } = reading
  return board.map((c, i) => ({
    ...(c ? { ...card(c), t: rooms[c.id].max > 1 ? c.t : 0, name: fullName(c) } : {}),
    ...(ask.key === 'board' && ask.i === i ? { asked: true } : {}),
  }))
}
const shown = ['rarity', 'packs', 'rare', 'chestRarity', 'rareChests', 'rareEffect', 'rareMods', 'magic']
function bonuses(board) {
  const mods = displayedTotals(board, undefined, rules())
  const keys = [...new Set([...(state.smithies ? ['chestRarity', 'golemEffect', 'rareChests'] : []), ...shown, ...Object.keys(mods)])].filter((k) => mods[k])
  return keys.map((k) => [labels[k], percent(mods[k])])
}
function status(board) {
  const { count } = forecast(board)
  const target = layoutOf(state)
  const size = some(count, 'room')
  if (state.rush && !state.run) return routeStatus(bossRoute(board), board)
  if (target && !more.money) {
    const { done, total } = layoutStatus(view === 'goal' && plan ? plan.board : board, target)
    return `Layout: ${done} of ${total} tiles · ${size}`
  }
  const { n, gain, lost } = pace(state.farm)
  const change2 = Math.round((gain - lost) * 10) / 10
  return size + (n < 3 ? '' : ` · ${change2 < 0 ? '−' : '+'}${Math.abs(change2).toFixed(1)} a run lately`)
}
function routeStatus(route, board) {
  if (route.stage === 'missing') return 'Mark the Architect or Royal Access'
  const boss = route.stage === 'atziri' ? 'Atziri' : 'the Architect'
  if (!route.tiles.length) return 'The way is blocked'
  if (route.ready) return doorsNeed(board) ? `The door to ${boss} is locked` : `The way to ${boss} is open`
  return `The way to ${boss}: ${some(route.gaps.length, 'gap')}`
}
function panel() {
  if (dialog) return [title(dialog.title), ...dialog.blocks]
  if (state.encounter) return consolePanel()
  if (state.run) return adjusting() ? updatePanel() : bossPanel()
  if (needsLayout()) return [title('Your own layout'), quiet('Paste a layout code first.'), buttons(button('Paste a code', 'layout', 'main'))]
  return { setup: setupPanel, plan: handPanel, review: turnPanel }[state.phase]()
}
function page() {
  if (state.encounter?.review && !plan) plan = planEncounter(state)
  if (!state.encounter && !state.run) solve()
  if (view === 'goal') lookAhead()
  const asking = dialog?.spot && reading?.ask && reading.result.board
  const reviewing = !asking && state.phase === 'review' && plan && !state.encounter && !state.run && !needsLayout()
  const board = asking ? state.board.map((_, i) => asking[i] ?? null) : shownBoard()
  const now = state.run ? advice() : null
  const loose = asking ? [] : disconnected(board)
  const say = notice
  notice = ''
  if (heard && !('at' in heard)) heard.at = state
  return {
    phase: state.encounter ? 'console' : state.run ? 'run' : state.phase,
    turn: state.turn,
    goal: strategy(),
    money: more.money,
    board: asking ? readCells(board) : cells(board, now),
    brush: brush ? (brush.id === 'erase' ? 'erase' : card(brush)) : null,
    view: reviewing ? view : '',
    views: reviewing ? [['current', 'Now'], ['plan', 'This turn'], ['after', 'After the run'], ['goal', state.rush ? 'Way to the boss' : layoutOf(state) ? 'The layout' : 'What may come']] : [],
    gaps: loose.length ? `Not connected to the entrance: ${places(loose)}. They give nothing.` : '',
    bonuses: bonuses(board),
    status: asking ? some(board.filter((c) => c && c.id !== 'path' && c.id !== 'architect').length, 'room') + ' read so far' : status(board),
    heard: heard && heard.at === state ? { note: heard.note, undo: !!heard.undo, tone: heard.tone ?? '' } : null,
    notice: say,
    blocks: panel().flat().filter(Boolean),
    undo: undo.length > 0,
    redo: redo.length > 0,
    layout: state.layout,
    geometry,
    moves: reviewing || state.encounter?.review ? plan.moves.map(({ i }, n) => [n + 1, i, gameName(plan.cards?.[plan.moves[n].index] ?? plan.moves[n].card)]) : [],
    save: JSON.stringify({ state, more }),
  }
}

const answer = (work) => {
  work()
  return JSON.stringify(page())
}
globalThis.temple = {
  learn,
  settings,
  load: (saved) =>
    answer(() => {
      undo = []
      redo = []
      brush = runTool = dialog = reading = heard = null
      fresh()
      state = initial()
      more = { money: '', hand: false }
      if (!saved) return
      try {
        const kept = JSON.parse(saved)
        state = restore(JSON.stringify(kept.state))
        more = { money: moneyRooms.includes(kept.more?.money) ? kept.more.money : '', hand: !!kept.more?.hand, own: typeof kept.more?.own === 'string' ? kept.more.own : '' }
      } catch {
        heard = { note: 'Your saved temple couldn’t be read, so this starts with an empty one.', tone: 'bad' }
      }
    }),
  act: (name, ...rest) => answer(() => acts[name]?.(...rest)),
  see: (...a) => answer(() => received(read(...a))),
  scan: (...a) => JSON.stringify(read(...a)),
  page: () => answer(() => {}),
  names: () =>
    Object.fromEntries(Object.keys(rooms).flatMap((id) => Array.from({ length: rooms[id].max - minimum(id) + 1 }, (_, n) => [`${id} ${n + minimum(id)}`, gameName(tile(id, n + minimum(id)))]))),
}
