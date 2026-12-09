// Íconos del prototipo de Figma (trazos SVG propios, sin librería).
import type { ReactNode } from "react";

const paths: Record<string, ReactNode> = {
  sun: (
    <>
      <circle cx="12" cy="12" r="4" />
      <path d="M12 2v2M12 20v2M4.93 4.93l1.42 1.42M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.42-1.42M17.66 6.34l1.41-1.41" />
    </>
  ),
  chart: <path d="M4 19V9M10 19V5M16 19v-7M22 19H2" />,
  clock: (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 7v5l3 2" />
    </>
  ),
  sliders: (
    <>
      <path d="M4 7h10M18 7h2M4 17h2M10 17h10" />
      <circle cx="16" cy="7" r="2" />
      <circle cx="8" cy="17" r="2" />
    </>
  ),
  radio: (
    <>
      <rect x="3" y="6" width="18" height="14" rx="3" />
      <path d="m7 6 10-4M7 11h6" />
      <circle cx="16.5" cy="14.5" r="2.5" />
      <path d="M7 16h4" />
    </>
  ),
  play: <path d="m9 7 9 5-9 5V7Z" fill="currentColor" stroke="none" />,
  pause: <path d="M9 7v10M15 7v10" />,
  heart: (
    <path d="M20.8 5.8a5.3 5.3 0 0 0-7.5 0L12 7.1l-1.3-1.3a5.3 5.3 0 0 0-7.5 7.5L12 22l8.8-8.7a5.3 5.3 0 0 0 0-7.5Z" />
  ),
  thumbUp: (
    <>
      <path d="M7 10v11H4a1 1 0 0 1-1-1v-9a1 1 0 0 1 1-1h3Z" />
      <path d="M7 10l4.2-7.4A1.9 1.9 0 0 1 14.7 4l-.9 5h5.4a2 2 0 0 1 2 2.4l-1.5 7.6a2 2 0 0 1-2 1.6H7" />
    </>
  ),
  thumbDown: (
    <>
      <path d="M17 14V3h3a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-3Z" />
      <path d="M17 14l-4.2 7.4A1.9 1.9 0 0 1 9.3 20l.9-5H4.8a2 2 0 0 1-2-2.4L4.3 5a2 2 0 0 1 2-1.6H17" />
    </>
  ),
  back15: (
    <>
      <path d="M4 12a8 8 0 1 0 2.4-5.7L4 8.6" />
      <path d="M4 4v4.6h4.6" />
      <text x="12" y="15.5" fontSize="7" textAnchor="middle" fill="currentColor" stroke="none" fontWeight="700">
        15
      </text>
    </>
  ),
  fwd15: (
    <>
      <path d="M20 12a8 8 0 1 1-2.4-5.7L20 8.6" />
      <path d="M20 4v4.6h-4.6" />
      <text x="12" y="15.5" fontSize="7" textAnchor="middle" fill="currentColor" stroke="none" fontWeight="700">
        15
      </text>
    </>
  ),
  star: <path d="m12 3 2.8 5.7 6.2.9-4.5 4.4 1.1 6.2-5.6-2.9-5.6 2.9 1.1-6.2L3 9.6l6.2-.9L12 3Z" />,
  down: <path d="M6 9h12M8 13h8" />,
  chevron: <path d="m9 5 7 7-7 7" />,
  back: <path d="m15 5-7 7 7 7" />,
  arrow: <path d="M5 12h14M14 7l5 5-5 5" />,
  cloud: <path d="M7 18h10a4 4 0 0 0 .6-8 6 6 0 0 0-11.4 1.3A3.4 3.4 0 0 0 7 18Z" />,
  moon: <path d="M20 15.3A8.5 8.5 0 0 1 8.7 4 8.5 8.5 0 1 0 20 15.3Z" />,
  calendar: (
    <>
      <rect x="3" y="5" width="18" height="16" rx="3" />
      <path d="M3 10h18M8 3v4M16 3v4" />
    </>
  ),
};

export function Icon({ name, size = 20, strokeWidth = 1.8 }: { name: string; size?: number; strokeWidth?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={strokeWidth}
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {paths[name]}
    </svg>
  );
}

export function Wave({ dark = false }: { dark?: boolean }) {
  return (
    <div className={`wave ${dark ? "wave-dark" : ""}`} aria-hidden="true">
      {[8, 14, 21, 12, 28, 18, 10, 24, 15, 8].map((height, i) => (
        <i key={i} style={{ height }} />
      ))}
    </div>
  );
}
