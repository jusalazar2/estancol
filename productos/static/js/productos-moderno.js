document.addEventListener('DOMContentLoaded', function () {
  'use strict';
  const tarjetas = Array.from(document.querySelectorAll('[data-producto]'));
  const buscador = document.getElementById('buscador');
  const contador = document.getElementById('contador');
  const contadorLabel = document.getElementById('contador-label');
  const vacio = document.getElementById('vacio');
  const botones = Array.from(document.querySelectorAll('[data-filtro]'));
  let categoria = 'todos';
  let productoOrigen = null;
  const normalizar = texto => texto.toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g, '');

  function filtrar() {
    const consulta = normalizar(buscador.value.trim());
    let visibles = 0;
    tarjetas.forEach(function (tarjeta) {
      const visible = (categoria === 'todos' || tarjeta.dataset.categoria === categoria) && normalizar(tarjeta.dataset.buscar).includes(consulta);
      tarjeta.classList.toggle('d-none', !visible);
      if (visible) visibles++;
    });
    contador.textContent = visibles;
    contadorLabel.textContent = visibles === 1 ? contadorLabel.dataset.singular : contadorLabel.dataset.plural;
    vacio.classList.toggle('d-none', visibles > 0);
  }

  botones.forEach(function (boton) {
    boton.addEventListener('click', function () {
      categoria = boton.dataset.filtro;
      botones.forEach(function (otro) {
        const activo = otro === boton;
        otro.classList.toggle('is-active', activo);
        otro.setAttribute('aria-pressed', String(activo));
      });
      filtrar();
    });
  });
  buscador.addEventListener('input', filtrar);
  filtrar();

  document.querySelectorAll('[data-proyecto]').forEach(function (boton) {
    boton.addEventListener('click', function () {
      const actual = boton.closest('.modal');
      const destino = document.querySelector(boton.dataset.proyecto);
      if (!actual || !destino) return;
      productoOrigen = actual;
      actual.addEventListener('hidden.bs.modal', function () {
        bootstrap.Modal.getOrCreateInstance(destino).show();
      }, { once: true });
      bootstrap.Modal.getOrCreateInstance(actual).hide();
    });
  });

  document.querySelectorAll('[data-volver-producto]').forEach(function (boton) {
    boton.addEventListener('click', function () {
      const galeria = boton.closest('.modal');
      if (!productoOrigen) return;
      const origen = productoOrigen;
      galeria.addEventListener('hidden.bs.modal', function () {
        bootstrap.Modal.getOrCreateInstance(origen).show();
      }, { once: true });
      bootstrap.Modal.getOrCreateInstance(galeria).hide();
    });
  });

  document.querySelectorAll('.productos-gallery__photo').forEach(function (foto) {
    foto.addEventListener('click', function () {
      const activa = foto.classList.contains('is-expanded');
      foto.closest('.productos-gallery').querySelectorAll('.productos-gallery__photo').forEach(function (otra) {
        otra.classList.remove('is-expanded'); otra.setAttribute('aria-pressed', 'false');
      });
      if (!activa) { foto.classList.add('is-expanded'); foto.setAttribute('aria-pressed', 'true'); }
    });
  });
  document.querySelectorAll('.productos-gallery').forEach(function (galeria) {
    galeria.addEventListener('hide.bs.modal', function () {
      galeria.querySelectorAll('.productos-gallery__photo').forEach(function (foto) {
        foto.classList.remove('is-expanded'); foto.setAttribute('aria-pressed', 'false');
      });
    });
  });
  document.addEventListener('keydown', function (event) {
    const foto = document.querySelector('.productos-gallery__photo.is-expanded');
    if (event.key === 'Escape' && foto) {
      event.preventDefault(); event.stopPropagation(); foto.click(); foto.focus();
    }
  }, true);

  function abrirPorHash() {
    let id;
    try { id = decodeURIComponent(location.hash.slice(1)); } catch (_) { return; }
    if (!id) return;
    const filtro = botones.find(boton => boton.dataset.id === id);
    if (filtro) {
      buscador.value = ''; filtro.click(); document.getElementById('catalogo').scrollIntoView(); return;
    }
    const tarjeta = tarjetas.find(item => item.dataset.id === id);
    if (tarjeta) {
      buscador.value = '';
      const todos = botones.find(boton => boton.dataset.filtro === 'todos');
      if (todos) todos.click();
      const boton = tarjeta.querySelector('[data-bs-target]');
      const modal = boton && document.querySelector(boton.dataset.bsTarget);
      if (modal) bootstrap.Modal.getOrCreateInstance(modal).show(boton);
    }
  }
  abrirPorHash();
  window.addEventListener('hashchange', abrirPorHash);
});
