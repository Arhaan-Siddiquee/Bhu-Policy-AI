import Link from 'next/link';

export function Brand({ href = '/' }: { href?: string }) {
  return (
    <Link className="brand" href={href} aria-label="BhuPolicy AI home">
      <svg aria-hidden="true" width="36" height="36" viewBox="0 0 36 36" fill="currentColor">
        <path d="M1 12 18 3l17 9-17 9L1 12Z" />
        <path d="m1 18 4.6-2.45L18 22.1l12.4-6.55L35 18l-17 9L1 18Z" opacity=".8" />
        <path d="m1 24 4.6-2.45L18 28.1l12.4-6.55L35 24l-17 9L1 24Z" opacity=".55" />
      </svg>
      <span>BhuPolicy <span>AI</span></span>
    </Link>
  );
}
