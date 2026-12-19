interface DecorativeBandProps {
  className: string;
}

export default function DecorativeBand({ className }: DecorativeBandProps) {
  return <div aria-hidden="true" className={`pointer-events-none ${className}`} />;
}
