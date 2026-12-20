function MissionVisionBlock({ title, description }: { title: string; description: string }) {
  return (
    <article>
      <h2 className="text-2xl font-extrabold text-[#20e1d7] sm:text-3xl">{title}</h2>
      <p className="mt-2 text-sm font-semibold text-[#20e1d7]">Our {title}</p>
      <p className="mt-3 text-sm leading-6 text-teal-50/90">{description}</p>
    </article>
  );
}

export default function MissionVisionSection() {
  return (
    <section className="relative z-[1] mx-auto -mt-16 max-w-6xl px-5 sm:-mt-20 sm:px-8">
      <div className="grid gap-8 bg-[#003b39] px-6 py-8 text-white shadow-2xl shadow-teal-950/20 sm:px-10 sm:py-10 md:grid-cols-2 md:gap-12">
        <MissionVisionBlock
          title="Mission"
          description="To simplify and accelerate everyday document and ID photo printing by delivering an intelligent, self-service platform that eliminates operational bottlenecks, minimizes printing time and cost, and provides a seamless printing experience for students, employees, and print shop operators alike."
        />
        <MissionVisionBlock
          title="Vision"
          description="To lead the modernization of local printing services by empowering print centers with smart, affordable, and hardware-integrated software solutions that reduce operational friction, improve efficiency, and uplift local print communities toward commercial competitiveness."
        />
      </div>
    </section>
  );
}
