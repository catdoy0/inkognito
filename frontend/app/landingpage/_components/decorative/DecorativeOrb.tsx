interface DecorativeOrbProps {
  className: string;
}

export default function DecorativeOrb({ className }: DecorativeOrbProps) {
  return <div aria-hidden="true" className={`pointer-events-none rounded-full ${className}`} />;
}
