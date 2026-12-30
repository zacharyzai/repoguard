<template>
  <svg
    class="blueprint"
    viewBox="0 0 206 126"
    aria-hidden="true"
    fill="none"
    stroke-linejoin="round"
    stroke-linecap="round"
  >
    <defs>
      <pattern width="9" height="9" patternUnits="userSpaceOnUse" id="dots">
        <circle cx="1" cy="1" r=".85" fill="#c1c5b9" />
      </pattern>
      <radialGradient id="fade">
        <stop offset=".38" stop-color="white" />
        <stop offset="1" stop-color="black" />
      </radialGradient>
      <mask id="mesh">
        <ellipse cx="103" cy="64" rx="103" ry="62" fill="url(#fade)" />
      </mask>
    </defs>
    <path d="M0 0h206v126H0z" fill="url(#dots)" mask="url(#mesh)" />
    <g stroke="#7e8874" stroke-width="1.15">
      <path fill="#ebeee3" d="m46 78 64-33 51 25v6l-64 34-51-26z" />
      <path fill="#f9faf5" d="m46 78 64-33 51 25-64 34z" />
      <path d="M97 104v6" />
      <path
        fill="#c1d987"
        stroke="#627047"
        d="m46 61 64-33 51 25v6l-64 34-51-26z"
      />
      <path fill="#dfedba" stroke="#687752" d="m46 61 64-33 51 25-64 34z" />
      <path d="M97 87v6" />
      <path fill="#f1f3ec" d="m46 43 64-33 51 25v6L97 75 46 49z" />
      <path fill="#fffffc" d="m46 43 64-33 51 25-64 34z" />
      <path
        d="M97 69v6M62 43l47-24M70 47l12-6m5-3 14-7m6-3 9-5M78 51l22-11m6-3 16-9M87 55l11-6m5-2 14-8M95 59l9-5"
        stroke-width="1.7"
      />
      <path
        stroke-dasharray="2 4"
        d="M46 34V20m115 46v22M97 115v7M38 44H20m149 9h20"
      />
    </g>
  </svg>
</template>
