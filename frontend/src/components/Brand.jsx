import React from 'react'
import { Link } from 'react-router-dom'

export function BrandMark({ size = 40, className = '' }) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 120 110"
      fill="none"
      aria-hidden="true"
    >
      {/* Interlocked TK workflow connections */}
      <path
        d="M18 20 H98 M55 20 V90 M55 55 L98 20 M55 55 L98 90"
        stroke="#B49A65"
        strokeWidth="4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />

      {/* Workflow nodes */}
      <circle cx="18" cy="20" r="6" fill="#BD8797"/>
      <circle cx="55" cy="20" r="6" fill="#BD8797"/>
      <circle cx="55" cy="55" r="8" fill="#653747"/>
      <circle cx="55" cy="90" r="6" fill="#BD8797"/>
      <circle cx="98" cy="20" r="7" fill="#653747"/>
      <circle cx="98" cy="90" r="7" fill="#653747"/>
    </svg>
  )
}
export function Brand({ compact = false }) {
  return <Link to="/" className="brand" aria-label="TaskKernel home"><BrandMark size={compact?31:55}/><span className="brand-name">TaskKernel<span className="brand-star">.</span></span></Link>
}
export function Botanical({ className = '' }) {
  const id = React.useId();

  const leaves = [
    [144, 395, -65, 1.05],
    [142, 348, 48, 1.1],
    [148, 300, -68, 1.2],
    [166, 251, 48, 1.15],
    [192, 199, -55, 0.95],
    [213, 151, 48, 0.9],
    [226, 104, -40, 0.8],
    [245, 55, 25, 0.65]
  ];

  return (
    <svg
      className={className}
      viewBox="0 0 360 460"
      fill="none"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id={`${id}-rose`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#FFF1F0" />
          <stop offset="40%" stopColor="#E8BCC9" />
          <stop offset="75%" stopColor="#C78C9F" />
          <stop offset="100%" stopColor="#9D6077" />
        </linearGradient>

        <linearGradient id={`${id}-gold`}>
          <stop offset="0%" stopColor="#94703C" />
          <stop offset="35%" stopColor="#E9D3A0" />
          <stop offset="55%" stopColor="#FFF4D5" />
          <stop offset="80%" stopColor="#C3A06A" />
          <stop offset="100%" stopColor="#98713D" />
        </linearGradient>

        <filter id={`${id}-texture`}>
          <feTurbulence
            type="fractalNoise"
            baseFrequency=".65"
            numOctaves="3"
            stitchTiles="stitch"
          />
          <feColorMatrix type="saturate" values="0" />
          <feComposite in2="SourceGraphic" operator="in" />
          <feBlend in="SourceGraphic" mode="soft-light" />
        </filter>
      </defs>

      {/* Delicate golden stem */}
      <path
        d="M144 457 C150 342 104 299 167 212
           C216 144 199 85 247 22"
        stroke={`url(#${id}-gold)`}
        strokeWidth="2.3"
      />

      {/* Textured rose petals and golden veins */}
      {leaves.map(([x, y, angle, scale], i) => (
        <g
          key={i}
          transform={`translate(${x} ${y}) rotate(${angle}) scale(${scale})`}
        >
          <path
            d="M0 0 C-36 -22 -40 -65 0 -105
               C35 -73 39 -30 0 0Z"
            fill={`url(#${id}-rose)`}
            stroke={`url(#${id}-gold)`}
            strokeWidth=".9"
            filter={`url(#${id}-texture)`}
            opacity=".88"
          />

          <g stroke={`url(#${id}-gold)`} strokeWidth=".8">
            <path d="M0 0 Q-4 -55 0 -105" />
            <path d="M-2 -22 Q-18 -35 -24 -49" />
            <path d="M-3 -43 Q-22 -56 -23 -70" />
            <path d="M-2 -65 Q-13 -78 -12 -87" />
            <path d="M-2 -22 Q18 -35 24 -49" />
            <path d="M-3 -43 Q22 -56 23 -70" />
            <path d="M-2 -65 Q13 -78 12 -87" />
          </g>
        </g>
      ))}

      {/* Champagne-gold dust */}
      {Array.from({ length: 110 }, (_, i) => (
        <circle
          key={i}
          cx={35 + ((i * 73) % 290)}
          cy={15 + ((i * 47) % 430)}
          r={0.4 + (i % 4) * 0.32}
          fill={i % 3 === 0 ? '#F5DEAC' : '#B89A60'}
          opacity={0.25 + (i % 5) * 0.13}
        />
      ))}

      {/* Fine metallic sparkles */}
      {[[55, 105], [300, 90], [285, 220],
        [75, 310], [310, 375], [115, 45]].map(([x, y], i) => (
        <path
          key={i}
          transform={`translate(${x} ${y})`}
          d="M0 -9 Q1 -1 7 0 Q1 1 0 9
             Q-1 1 -7 0 Q-1 -1 0 -9Z"
          fill={`url(#${id}-gold)`}
        />
      ))}
    </svg>
  );
}