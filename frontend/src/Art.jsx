import React from "react";
const arr = (n, f) => Array.from({ length: n }, (_, i) => f(i));
export function Campus() {
  return (
    <svg
      className="campus"
      viewBox="0 0 780 250"
      preserveAspectRatio="xMaxYMax slice"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="sky" x2="0.15" y2="1">
          <stop stopColor="#ffb184" />
          <stop offset="1" stopColor="#ffdfaf" />
        </linearGradient>
        <linearGradient id="fade">
          <stop stopColor="#ffebd9" />
          <stop offset=".46" stopColor="#ffebd9" stopOpacity="0" />
        </linearGradient>
        <filter id="grain">
          <feTurbulence
            type="fractalNoise"
            baseFrequency=".66"
            numOctaves="3"
            stitchTiles="stitch"
          />
        </filter>
        <g id="pine">
          <path d="M-1 0v-25h2V0" stroke="#542f42" strokeWidth="2" />
          <path
            d="M0-103C-4-101-13-55-11-28S11-9 11-32 5-98 0-103"
            fill="currentColor"
          />
          <path d="M1-93Q-4-49 0-13Q18-14 1-93" opacity=".19" />
        </g>
        <g id="hall">
          <path d="M0 0h151v82H0z" fill="#da6540" />
          <path d="M0 0h151v8H0z" fill="#9b3d39" />
          {arr(8, (i) => (
            <g key={i} transform={`translate(${6 + i * 18} 12)`}>
              <path
                fill="#763440"
                d="M0 21V6a5 5 0 0 1 10 0v15Zm0 29V33a5 5 0 0 1 10 0v17Z"
              />
              <path stroke="#ffb56d" d="M-1 22h12M-1 51h12" />
            </g>
          ))}
          <path fill="#8d3840" d="M-6 0l16-23h125l21 23Z" />
          <path fill="#ff9e57" d="M-7 0h163v3H-7z" />
        </g>
      </defs>
      <path fill="url(#sky)" d="M0 0H780V250H0Z" />
      <circle cx="528" cy="121" r="82" fill="#fff1bc" />
      <g fill="#ffe6c3" opacity=".8">
        <path d="M276 81q22-8 48-7 20-23 51-6 19-5 38 9l43 4ZM646 57l27-5q17-18 43-9 23-9 40 7l24 5ZM376 109l46-5 64 5Z" />
      </g>
      <path
        fill="#f29867"
        d="M0 191Q140 176 245 135T448 150Q530 183 645 121T810 89V250H0"
      />
      <path
        fill="#e57654"
        d="M106 220Q297 129 412 170T660 150T790 108V250H106"
      />
      <g stroke="#783b3b" strokeWidth="2" strokeLinecap="round" fill="none">
        {[
          [430, 54, 1],
          [457, 39, 0.7],
          [465, 65, 0.58],
          [686, 80, 0.68],
          [705, 69, 0.45],
        ].map(([x, y, s], i) => (
          <path
            key={i}
            transform={`translate(${x} ${y}) scale(${s})`}
            d="M-8-3Q-2-3 0 2Q3-3 9-3"
          />
        ))}
      </g>
      {arr(32, (i) => (
        <circle
          key={i}
          cx={300 + i * 17}
          cy={190 + Math.cos(i * 1.27) * 12}
          r={15 + (i % 5) * 3}
          fill="#bd5140"
        />
      ))}
      <use href="#hall" x="419" y="178" />
      <use href="#hall" x="620" y="166" />
      <g transform="translate(589 0)">
        <path fill="#85313a" d="M-32 149V80h64v69Z" />
        <path fill="#f88b4b" d="M-30 80h42v69h-42Z" />
        <path fill="#ffbc72" d="M-35 84h68v5h-68ZM-37 119h72v5h-72Z" />
        <path fill="#873038" d="M-36 83l9-12h49l13 12Z" />
        <path fill="#fda861" d="M-25 71V55a22 22 0 0 1 44 0v16Z" />
        <path fill="#8a3440" d="M-27 53Q-26 36-6 31V19h4v12Q15 34 22 53Z" />
        <path stroke="#66303a" strokeWidth="1.7" d="M-4 30V9" />
        {arr(3, (i) => (
          <path
            key={i}
            transform={`translate(${-21 + 14 * i} 55)`}
            d="M0 16V6a5 5 0 0 1 10 0v10Z"
            fill="#783642"
          />
        ))}
        <circle
          cx="-9"
          cy="104"
          r="12"
          fill="#ffe1a2"
          stroke="#953e3a"
          strokeWidth="2"
        />
        <path d="M-9 96v8l6 3" stroke="#65303c" strokeWidth="2" fill="none" />
        <path fill="#733142" d="M-78 164l69-40 88 38v83H-78Z" />
        <path fill="#f89954" d="M-81 165l72-39 72 39Z" />
        <path fill="#a13932" d="M-62 160l53-28 52 28Z" />
        <circle cx="-9" cy="149" r="7" fill="#ffbf76" />
        <path d="M-81 164H64v8H-81Z" fill="#ffbf74" />
        {arr(7, (i) => (
          <g key={i} transform={`translate(${-73 + i * 20} 173)`}>
            <path fill="#ffae69" d="M0 0h10l1 62H-1Z" />
            <path fill="#d55e3c" d="M7 0h4v62H7Z" />
            <path fill="#ffcd83" d="M-2 0h15v5H-2Z" />
          </g>
        ))}
        <path fill="#ef8851" d="M-84 233H65v6H-84ZM-89 241H70v5H-89Z" />
      </g>
      {[
        [395, 230, 0.65],
        [427, 244, 1.04],
        [449, 249, 0.79],
        [492, 243, 0.95],
        [666, 249, 1.13],
        [694, 248, 0.87],
        [738, 250, 1.6],
        [759, 250, 1.25],
      ].map(([x, y, s], i) => (
        <use
          key={i}
          href="#pine"
          color={i % 2 ? "#622c40" : "#933b3a"}
          transform={`translate(${x} ${y}) scale(${s})`}
        />
      ))}
      {arr(28, (i) => (
        <circle
          key={i}
          cx={256 + i * 21}
          cy={242 + Math.sin(i * 0.55) * 12}
          r={i < 13 ? 24 : 14}
          fill={i % 3 === 0 ? "#983536" : "#ac4136"}
        />
      ))}
      <path fill="#60273b" d="M0 250Q282 172 491 248Q664 261 780 209V250Z" />
      <path filter="url(#grain)" opacity=".13" d="M0 0H780V250H0Z" />
      <path fill="url(#fade)" d="M0 0H780V250H0Z" />
    </svg>
  );
}
export function Poster({ i }) {
  return (
    <svg className="poster" viewBox="0 0 64 64">
      <rect
        width="64"
        height="64"
        fill={["#ffac6c", "#c9c3ff", "#c5dfa8", "#f1cc65"][i % 4]}
      />
      {i % 4 === 0 ? (
        <g fill="#de4822">
          {arr(14, (j) => (
            <rect
              key={j}
              x="28"
              y="-6"
              width="8"
              height="37"
              transform={`rotate(${(j * 360) / 14} 32 32)`}
            />
          ))}
          <circle cx="32" cy="32" r="12" fill="#ffe3a0" />
        </g>
      ) : i % 4 === 1 ? (
        <g fill="none" stroke="#5240b5" strokeWidth="3.4">
          {arr(8, (j) => (
            <ellipse
              key={j}
              rx="17"
              ry="27"
              cx="32"
              cy="32"
              transform={`rotate(${j * 13} 32 32)`}
            />
          ))}
        </g>
      ) : (
        <g fill={i % 4 === 2 ? "#21765b" : "#be542c"}>
          {arr(9, (j) => (
            <path
              key={j}
              transform={`translate(${(j % 3) * 22} ${Math.floor(j / 3) * 22})`}
              d="M0 22Q0 0 22 0Q22 22 0 22"
            />
          ))}
        </g>
      )}
    </svg>
  );
}
