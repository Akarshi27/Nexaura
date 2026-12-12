import { useId } from 'react';

interface MascotProps {
  size?: number;
  withHalo?: boolean;
}

/**
 * Custom vector illustration matching the reference assistant graphic:
 * glossy dark-visor chat-robot head with luminous cyan-blue-violet outer bezel,
 * glowing cyan vertical eyes, bottom-left speech tail, and top-right 3D cyan/white '+' badge.
 */
export function AssistantMascot({ size = 104, withHalo = true }: MascotProps) {
  const uid = useId().replace(/:/g, '');
  const rimId = `nexRim-${uid}`;
  const visorId = `nexVisor-${uid}`;
  const eyeGlowId = `nexEyeGlow-${uid}`;
  const plusBgId = `nexPlusBg-${uid}`;
  const shadowId = `nexShadow-${uid}`;

  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 120 120"
      fill="none"
      role="img"
      aria-label="NEXAURA IT Assistant"
    >
      <defs>
        <linearGradient id={rimId} x1="20" y1="24" x2="96" y2="96" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#3EF2FF" />
          <stop offset="35%" stopColor="#28C3F8" />
          <stop offset="68%" stopColor="#4F79F6" />
          <stop offset="100%" stopColor="#D77DF8" />
        </linearGradient>

        <linearGradient id={visorId} x1="30" y1="30" x2="88" y2="88" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#0D1D45" />
          <stop offset="55%" stopColor="#070F29" />
          <stop offset="100%" stopColor="#121A44" />
        </linearGradient>

        <radialGradient id={eyeGlowId} cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#D8FCFF" />
          <stop offset="55%" stopColor="#6CEBFF" />
          <stop offset="100%" stopColor="#28C4FA" />
        </radialGradient>

        <linearGradient id={plusBgId} x1="74" y1="14" x2="104" y2="44" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="#FFFFFF" />
          <stop offset="55%" stopColor="#DCF6FF" />
          <stop offset="100%" stopColor="#8DE4FF" />
        </linearGradient>

        <filter id={shadowId} x="0" y="0" width="120" height="120" filterUnits="userSpaceOnUse">
          <feDropShadow dx="0" dy="6" stdDeviation="6" floodColor="#3A64A8" floodOpacity="0.18" />
        </filter>
      </defs>

      {withHalo && (
        <circle cx="59" cy="61" r="49" fill="#FFFFFF" fillOpacity="0.72" />
      )}

      <g filter={`url(#${shadowId})`}>
        {/* Outer luminous chat-robot shell with speech tail */}
        <path
          d="M25 53C25 35.5 38.8 25 59 25C79.2 25 93 35.5 93 53V64.5C93 80.5 79.2 91 59 91H45.2L32.8 98.8C30.8 100 28.4 98.5 28.7 96.2L29.9 86.2C26.7 81.4 25 74.2 25 64.5V53Z"
          fill={`url(#${rimId})`}
        />

        {/* Subtle top-left rim sheen */}
        <path
          d="M30.5 46C32.5 34.5 42.5 28.5 58.5 28.5C72.5 28.5 82 33 86.5 41.5"
          stroke="#BDF9FF"
          strokeOpacity="0.7"
          strokeWidth="2"
          strokeLinecap="round"
        />

        {/* Deep navy glossy visor screen */}
        <rect x="31.5" y="32" width="55" height="51" rx="18" fill={`url(#${visorId})`} />

        {/* Subtle glossy reflection on visor */}
        <path
          d="M41 37.5C47 35.5 70 35.5 77 37.5"
          stroke="#67A9FF"
          strokeOpacity="0.32"
          strokeWidth="2.2"
          strokeLinecap="round"
        />

        {/* Glowing cyan eyes */}
        <rect x="44.5" y="48.5" width="8.5" height="17" rx="4.25" fill={`url(#${eyeGlowId})`} />
        <rect x="64" y="48.5" width="8.5" height="17" rx="4.25" fill={`url(#${eyeGlowId})`} />

        {/* Soft eye highlights */}
        <circle cx="48.8" cy="52.2" r="1.4" fill="#FFFFFF" fillOpacity="0.9" />
        <circle cx="68.3" cy="52.2" r="1.4" fill="#FFFFFF" fillOpacity="0.9" />
      </g>

      {/* Top-right 3D icy cyan/white '+' badge */}
      <g>
        <path
          d="M89.5 14C92.8 14 95.5 16.7 95.5 20V23.5H99C102.3 23.5 105 26.2 105 29.5C105 32.8 102.3 35.5 99 35.5H95.5V39C95.5 42.3 92.8 45 89.5 45C86.2 45 83.5 42.3 83.5 39V35.5H80C76.7 35.5 74 32.8 74 29.5C74 26.2 76.7 23.5 80 23.5H83.5V20C83.5 16.7 86.2 14 89.5 14Z"
          fill={`url(#${plusBgId})`}
          stroke="#59DDFB"
          strokeWidth="2"
        />
        <path
          d="M89.5 21.5V37.5M81.5 29.5H97.5"
          stroke="#27A8E8"
          strokeWidth="2.8"
          strokeLinecap="round"
        />
      </g>
    </svg>
  );
}
