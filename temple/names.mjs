// What the game calls the rooms at each tier, and the medallions. Source: raiddex.com (game data, read 1 Jan 2027), checked with a picture of the console.
import { biomes, rooms } from './solver/rooms.mjs'
import { medallions } from './solver/state.mjs'

const tiers = {
  garrison: ['Guardhouse', 'Barracks', 'Hall of War', 'Warrior Assembly'],
  commander: ['Commander’s Chamber', 'Commander’s Hall', 'Commander’s Headquarters', 'Commander’s Station'],
  armoury: ['Depot', 'Arsenal', 'Gallery', 'Royal Reserves'],
  smithy: ['Bronzeworks', 'Chamber of Iron', 'Golden Forge', 'Immaculate Forge'],
  generator: ['Dynamo', 'Shrine of Empowerment', 'Solar Nexus', 'Infinite Horizon'],
  spymaster: ['Spymaster’s Study', 'Hall of Shadows', 'Omnipresent Panopticon', 'Espionage Core'],
  legion: ['', 'Viper’s Loyals', 'Elite Legion', 'Unmatched Legionnaires'],
  synth: ['Prosthetic Research', 'Synthflesh Sanctum', 'Crucible of Transcendence', 'Supremacy of Function'],
  surgeon: ['Surgeon’s Ward', 'Surgeon’s Theatre', 'Surgeon’s Symphony', 'Surgical Glory'],
  transcendent: ['', 'Steelflesh Quarters', 'Collective Legion', 'Chamber of the Perfected'],
  alchemy: ['Chamber of Souls', 'Core Machinarium', 'Grand Phylactory', 'Decorous Phylactory'],
  thaumaturge: ['Thaumaturge’s Laboratory', 'Thaumaturge’s Cuttery', 'Thaumaturge’s Cathedral', 'Thaumaturge’s Culmination'],
  golem: ['Workshop', 'Automaton Lab', 'Stone Legion', 'Precision of Science'],
  corruption: ['Crimson Hall', 'Catalyst of Corruption', 'Locus of Corruption', 'Rapture of Corruption'],
  sacrifice: ['Altar of Sacrifice', 'Hall of Offerings', 'Apex of Oblation', 'Empyrean of Blood'],
  vault: ['Sealed Vault'],
  reward: ['Kishara’s Vault'],
  gems: ['Vault of Reverence'],
  augments: ['Jiquani’s Vault'],
  tablets: ['Tablet Research Vault'],
  ...Object.fromEntries(biomes.map((b) => [b, ['Terraforming Research: ' + b]])),
}
export const roman = ['', 'I', 'II', 'III', 'IV']
const exits = ['NE', 'SE', 'SW', 'NW']
export const exitNames = (mask) => exits.filter((_, bit) => mask & (1 << bit)).join(' ')

// "Guardhouse", as the game's card says
export const gameName = ({ id, t = 1 }) => tiers[id]?.[t - 1] || tiers[id]?.find(Boolean) || rooms[id].name
// "Garrison", the kind of room, where it isn't clear from the game's name
export const kindName = (id) => (tiers[id] && tiers[id].length > 1 && !tiers[id][0].startsWith(rooms[id].name) ? rooms[id].name : '')
export const fullName = (c) => (c.id === 'path' ? 'Path' : gameName(c) + (kindName(c.id) ? ` (${kindName(c.id)})` : '') + (rooms[c.id].max > 1 ? ` ${roman[c.t]}` : ''))
export const medalName = (item) => medallions[item.split(':')[0]][0] + '’s Medallion'
export const medalTitle = (item) => medalName(item) + (item.startsWith('add:') ? `: ${gameName({ id: item.slice(4) })}` : '')
export const medalHelp = {
  lock: 'Protects one room or Path once, when the temple closes.',
  upgrade: 'Raises a room by one tier, once per room.',
  reroll: 'Gives you new cards for all you haven’t placed.',
  add: 'Places the room that is written on it.',
  extra: 'On the Architect before you go in: one reward more.',
  reward: 'Rerolls one of the Architect’s rewards on your board.',
  waystone: 'Adds a random Waystone modifier to your temple, up to 8.',
}
