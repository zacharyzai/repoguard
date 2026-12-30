<script setup>
defineProps({ name: String });
const paths = {
  overview: "M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z",
  review: "m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16",
  history: "M3 11a9 9 0 1 1 2 7M3 5v6h6m3-4v6l4 2",
  settings:
    "M9 4l1-2h4l1 2 2 1 2-.2 2 3.5-1.4 2v3.4l1.4 2-2 3.5-2-.2-2 1-1 2h-4l-1-2-2-1-2 .2-2-3.5 1.4-2v-3.4L3 8.3l2-3.5L7 5zm6.5 8a3.5 3.5 0 1 0-7 0 3.5 3.5 0 0 0 7 0",
  folder: "M3 6a1 1 0 0 1 1-1h5l2 2h9a1 1 0 0 1 1 1v11H3z M3 10h18",
  search: "M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Zm-2 5 6 6",
  down: "m6 9 6 6 6-6",
  next: "m9 6 6 6-6 6",
  refresh: "M20 10a8 8 0 1 0-1 7M20 4v6h-6",
  run: "M6 4 19 12 6 20Z",
  code: "m8 7-5 5 5 5m8-10 5 5-5 5",
  copy: "M9 9h11v12H9zM15 6V3H4v12h2",
  wrap: "M3 6h18M3 12h14a3 3 0 0 1 0 6h-6m3-3-3 3 3 3M3 18h3",
  lock: "M5 10h14v11H5zM8 10V7a4 4 0 0 1 8 0v3m-4 5v2",
  check: "m4 12 5 5L20 6",
  info: "M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 11v5m0-9v.4",
  book: "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
  pulse: "M2 12h5l3-8 4 16 3-8h5",
  box: "M4 7l8-4 8 4v10l-8 4-8-4zM4 7l8 4 8-4m-8 4v10",
  fit: "M9 3H3v6m12-6h6v6M3 15v6h6m12-6v6h-6",
  close: "M6 6l12 12M6 18 18 6",
  file: "M5 3h9l5 5v13H5zM14 3v6h5M8 13h8M8 17h5",
  save: "M6 3h12v18l-6-4-6 4z",
  download: "M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5",
};
</script>
<template>
  <svg class="glyph" viewBox="0 0 24 24" aria-hidden="true">
    <path :d="paths[name]" :fill="name === 'run' ? 'currentColor' : 'none'" />
  </svg>
</template>
