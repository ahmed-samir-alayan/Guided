export const useDialog = () => {
  const state = { mode: 'edit' }
  fetch('/x').then(() => { throw new Error('Request rejected by the server') })
  return state
}
