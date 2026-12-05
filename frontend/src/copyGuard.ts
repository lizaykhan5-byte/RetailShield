// Blocks copying text from the website with the mouse or keyboard
// (select + Ctrl+C, right-click > Copy, Ctrl+X, dragging text out).
// Text boxes (input, textarea, select) still work normally, so people can still type and paste.
// Note: this only makes copying harder. It is not real security: anyone can still take a
// screenshot or open the browser developer tools, and the server still protects the data.

function isEditable(target: EventTarget | null): boolean {
  if (!(target instanceof HTMLElement)) return false;
  return target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName);
}

export function installCopyGuard() {
  const block = (e: Event) => {
    if (!isEditable(e.target)) e.preventDefault();
  };
  for (const name of ["copy", "cut", "contextmenu", "dragstart", "selectstart"]) {
    document.addEventListener(name, block);
  }
}
