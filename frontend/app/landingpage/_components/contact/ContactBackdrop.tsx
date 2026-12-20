import DecorativeBand from "@/app/landingpage/_components/decorative/DecorativeBand";
import DecorativeOrb from "@/app/landingpage/_components/decorative/DecorativeOrb";

export default function ContactBackdrop() {
  return (
    <div aria-hidden="true" className="pointer-events-none absolute inset-0 overflow-hidden">
      <DecorativeOrb className="absolute -right-20 -top-24 size-80 bg-cyan-300/10" />
      <DecorativeOrb className="absolute -bottom-28 left-[22%] size-72 bg-teal-200/10" />
      <DecorativeBand className="absolute -bottom-40 right-[18%] h-96 w-[46rem] rotate-[-18deg] bg-cyan-300/10" />
    </div>
  );
}
