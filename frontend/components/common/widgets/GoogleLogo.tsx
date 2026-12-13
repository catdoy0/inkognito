import googleLogoUrl from "../../../public/Google__G__logo.svg"
import Image from "next/image"

type GoogleLogoProps = {
  size?: number
  className?: string
  alt?: string
}

export default function GoogleLogo({
  size = 16,
  className,
  alt = "",
}: GoogleLogoProps) {
  return (
    <Image
      src={googleLogoUrl}
      alt={alt}
      aria-hidden={alt === "" ? true : undefined}
      width={size}
      height={size}
      className={className}
      draggable={false}
    />
  )
}
