const copyContact = document.querySelector('.author button')
copyContact.addEventListener('click', async () => {
  const id = copyContact.previousElementSibling
  try {
    await navigator.clipboard.writeText(id.textContent)
    copyContact.textContent = 'Copied'
  } catch {
    window.getSelection()?.selectAllChildren(id)
    copyContact.textContent = 'Copy manually'
  }
  setTimeout(() => { copyContact.textContent = 'Copy' }, 3000)
})
