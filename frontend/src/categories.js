export const CATEGORIES = {
  cardboard: { label: 'Cardboard', code: 'CB', color: 'var(--c-cardboard)', note: 'Flatten before recycling' },
  glass:     { label: 'Glass',     code: 'GL', color: 'var(--c-glass)',     note: 'Rinse before recycling' },
  metal:     { label: 'Metal',     code: 'MT', color: 'var(--c-metal)',     note: 'Cans, foil, and scrap' },
  paper:     { label: 'Paper',     code: 'PP', color: 'var(--c-paper)',    note: 'Keep dry and unshredded' },
  plastic:   { label: 'Plastic',   code: 'PL', color: 'var(--c-plastic)', note: 'Check resin code locally' },
  trash:     { label: 'General waste', code: 'TR', color: 'var(--c-trash)', note: 'Not recyclable' },
}

export function categoryMeta(name) {
  return CATEGORIES[name] || { label: name, code: '??', color: 'var(--ink-soft)', note: '' }
}
