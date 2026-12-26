const KEY = 'support.overview.v1'

/** The page state is kept so the overview opens instantly and keeps the manager's note. */
export const loadSaved = (storage, defaults) => ({ ...defaults, ...JSON.parse(storage.getItem(KEY) ?? '{}') })

export const save = (storage, state) => storage.setItem(KEY, JSON.stringify(state))
