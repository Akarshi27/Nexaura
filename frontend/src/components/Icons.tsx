import type { SVGProps } from 'react';

type IconProps = SVGProps<SVGSVGElement> & { size?: number };

export function BrandMark({ size = 24, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true" {...props}>
      <rect x="2" y="2" width="20" height="20" rx="5" fill="#101D35" />
      <path d="M7.5 16.5V7.5L13.5 14.5V7.5" stroke="#FAFBF8" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
      <circle cx="17" cy="16" r="1.75" fill="#50C4E5" />
    </svg>
  );
}

export function IconPlus({ size = 16, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <path d="M8 3.2V12.8M3.2 8H12.8" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
    </svg>
  );
}

export function IconChat({ size = 16, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <path
        d="M3 4.2C3 3.54 3.54 3 4.2 3H11.8C12.46 3 13 3.54 13 4.2V9.8C13 10.46 12.46 11 11.8 11H6.3L3.5 13.2V11H4.2C3.54 11 3 10.46 3 9.8V4.2Z"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function IconTicket({ size = 16, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <path
        d="M2.5 5C2.5 4.17 3.17 3.5 4 3.5H12C12.83 3.5 13.5 4.17 13.5 5V6.7C12.78 6.7 12.2 7.28 12.2 8C12.2 8.72 12.78 9.3 13.5 9.3V11C13.5 11.83 12.83 12.5 12 12.5H4C3.17 12.5 2.5 11.83 2.5 11V9.3C3.22 9.3 3.8 8.72 3.8 8C3.8 7.28 3.22 6.7 2.5 6.7V5Z"
        stroke="currentColor"
        strokeWidth="1.5"
      />
      <path d="M6.2 6.8H9.8M6.2 9.2H8.8" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  );
}

export function IconDocument({ size = 16, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <path
        d="M4 2.5H9.4L12.5 5.6V13C12.5 13.28 12.28 13.5 12 13.5H4C3.72 13.5 3.5 13.28 3.5 13V3C3.5 2.72 3.72 2.5 4 2.5Z"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <path d="M9.2 2.7V5.8H12.3M5.8 8.4H10.2M5.8 10.7H9.2" stroke="currentColor" strokeWidth="1.35" strokeLinecap="round" />
    </svg>
  );
}

export function IconShield({ size = 16, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <path
        d="M8 2.2L13 4.2V7.8C13 10.9 10.9 13.1 8 14C5.1 13.1 3 10.9 3 7.8V4.2L8 2.2Z"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <path d="M6 8L7.4 9.4L10.3 6.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function IconPaperclip({ size = 16, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <path
        d="M11.2 5.4L6.3 10.3C5.6 11 4.4 11 3.7 10.3C3 9.6 3 8.4 3.7 7.7L8.9 2.5C10 1.4 11.8 1.4 12.9 2.5C14 3.6 14 5.4 12.9 6.5L7.5 11.9C5.9 13.5 3.3 13.5 1.7 11.9"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
    </svg>
  );
}

export function IconSend({ size = 16, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <path d="M13.5 8L3 3L5.2 8L3 13L13.5 8Z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
    </svg>
  );
}

export function IconPanel({ size = 16, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <rect x="2.2" y="2.8" width="11.6" height="10.4" rx="1.6" stroke="currentColor" strokeWidth="1.5" />
      <path d="M9.6 2.8V13.2" stroke="currentColor" strokeWidth="1.5" />
    </svg>
  );
}

export function IconSearch({ size = 15, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <circle cx="7.2" cy="7.2" r="4.4" stroke="currentColor" strokeWidth="1.5" />
      <path d="M10.6 10.6L13.5 13.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  );
}

export function IconLogout({ size = 15, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <path d="M6.5 2.8H3.8C3.25 2.8 2.8 3.25 2.8 3.8V12.2C2.8 12.75 3.25 13.2 3.8 13.2H6.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M9.8 5.2L13 8L9.8 10.8M12.6 8H6.2" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function IconEye({ size = 16, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <path
        d="M1.8 8C3 5.3 5.3 4 8 4C10.7 4 13 5.3 14.2 8C13 10.7 10.7 12 8 12C5.3 12 3 10.7 1.8 8Z"
        stroke="currentColor"
        strokeWidth="1.45"
        strokeLinejoin="round"
      />
      <circle cx="8" cy="8" r="2" stroke="currentColor" strokeWidth="1.45" />
    </svg>
  );
}

export function IconEyeOff({ size = 16, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <path
        d="M2.2 2.2L13.8 13.8M6.5 4.2C7 4.07 7.5 4 8 4C10.7 4 13 5.3 14.2 8C13.7 9.1 13 10 12.1 10.7M9.6 11.7C9.1 11.9 8.56 12 8 12C5.3 12 3 10.7 1.8 8C2.4 6.7 3.2 5.7 4.2 5"
        stroke="currentColor"
        strokeWidth="1.45"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function IconTrash({ size = 14, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <path
        d="M3.2 4.5H12.8M6 4.5V3.1C6 2.77 6.27 2.5 6.6 2.5H9.4C9.73 2.5 10 2.77 10 3.1V4.5M5 4.5L5.5 12.6C5.53 13.1 5.95 13.5 6.45 13.5H9.55C10.05 13.5 10.47 13.1 10.5 12.6L11 4.5"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function IconArrowLeft({ size = 15, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <path
        d="M12.5 8H3.5M7 4.5L3.5 8L7 11.5"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function IconBell({ size = 15, ...props }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...props}>
      <path
        d="M8 2.2C5.8 2.2 4.5 3.8 4.5 6.1V8.8L3.2 10.6H12.8L11.5 8.8V6.1C11.5 3.8 10.2 2.2 8 2.2Z"
        stroke="currentColor"
        strokeWidth="1.45"
        strokeLinejoin="round"
      />
      <path d="M6.6 12.2C6.9 13 7.4 13.4 8 13.4C8.6 13.4 9.1 13 9.4 12.2" stroke="currentColor" strokeWidth="1.45" strokeLinecap="round" />
    </svg>
  );
}
