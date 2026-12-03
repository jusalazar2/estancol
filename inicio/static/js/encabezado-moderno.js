(() => {
  'use strict';
  const header = document.querySelector('.est-header');
  if (!header) return;
  const resetBranch = (branch) => {
    branch.querySelectorAll('.est-nav__expand[aria-expanded="true"]').forEach((button) => button.setAttribute('aria-expanded', 'false'));
    branch.querySelectorAll('.submenu.is-open').forEach((menu) => menu.classList.remove('is-open'));
  };
  header.querySelectorAll('.est-nav__expand').forEach((button) => {
    button.addEventListener('click', () => {
      const branch = button.closest('.est-nav__branch');
      const menu = document.getElementById(button.getAttribute('aria-controls'));
      const opening = button.getAttribute('aria-expanded') !== 'true';
      if (!branch || !menu) return;
      Array.from(branch.parentElement.children).forEach((sibling) => {
        if (sibling !== branch) resetBranch(sibling);
      });
      resetBranch(branch);
      if (opening) {
        button.setAttribute('aria-expanded', 'true');
        menu.classList.add('is-open');
      }
    });
  });
  const catalog = header.querySelector('.est-nav__menu');
  const dropdown = header.querySelector('#navbarDropdown');
  if (dropdown && catalog) dropdown.addEventListener('hidden.bs.dropdown', () => resetBranch(catalog));
  header.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape') return;
    const activeMenu = event.target.closest('.submenu.is-open');
    if (!activeMenu) return;
    event.preventDefault();
    event.stopPropagation();
    const button = header.querySelector(`[aria-controls="${CSS.escape(activeMenu.id)}"]`);
    activeMenu.classList.remove('is-open');
    if (button) { button.setAttribute('aria-expanded', 'false'); button.focus(); }
    resetBranch(activeMenu);
  });
})();
