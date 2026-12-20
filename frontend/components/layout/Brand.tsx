import Image from 'next/image';
import Link from 'next/link';

export function Brand({ href = '/' }: { href?: string }) {
  return (
    <Link className="brand" href={href} aria-label="BhuPolicy AI home">
      <Image src="/bhu.svg" alt="" width={40} height={40} unoptimized priority />
      <span>BhuPolicy <span>AI</span></span>
    </Link>
  );
}
