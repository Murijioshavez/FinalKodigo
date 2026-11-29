<template>
  <div class="landing">
    <section class="landing-hero grid items-center gap-10 rounded-[2rem] border border-line/70 px-5 py-10 sm:px-10 lg:grid-cols-[1.05fr_1fr] lg:gap-14 lg:px-12 lg:py-16 xl:px-16" aria-labelledby="home-title">
      <div class="relative z-10 min-w-0">
        <h1 id="home-title" class="max-w-xl text-balance text-[clamp(2.65rem,6vw,5.5rem)] font-extrabold leading-[1.02] tracking-[-0.055em]">
          Tu próximo torneo <span class="text-cyan">empieza aquí.</span>
        </h1>
        <p class="mt-5 max-w-md text-pretty text-base leading-relaxed text-muted sm:text-lg">
          Reúne a tus amigos, comparte la inscripción y sigue cada ronda hasta la final.
          También puedes unirte a un torneo abierto.
        </p>
        <div class="mt-7 grid gap-3 min-[480px]:flex min-[480px]:flex-wrap">
          <RouterLink class="button gap-3 sm:px-5" :to="{ name: 'signup' }">
            Crear cuenta <span aria-hidden="true">→</span>
          </RouterLink>
          <RouterLink class="button-secondary" :to="{ name: 'list' }">Explorar torneos</RouterLink>
        </div>
      </div>

      <figure class="landing-preview relative min-w-0 overflow-hidden rounded-2xl border border-line bg-panel" aria-labelledby="preview-caption">
        <figcaption id="preview-caption" class="flex flex-wrap items-baseline justify-between gap-1.5 border-b border-line/70 px-4 py-3 sm:px-5">
          <span class="font-bold tracking-tight">Copa del viernes</span>
          <span class="text-xs text-muted">Vista previa</span>
        </figcaption>
        <div class="preview-rounds grid grid-cols-[1fr_1fr] items-center gap-4 px-3 py-5 sm:gap-8 sm:px-5 sm:py-6">
          <div class="min-w-0">
            <p class="mb-3 text-xs font-bold text-cyan">Semifinales</p>
            <div class="preview-branches relative space-y-5 text-sm">
              <div class="preview-match rounded-lg border border-line bg-panel p-2 sm:p-3">
                <p class="font-semibold text-mint">Luna</p>
                <p class="mt-1 text-muted">Kai</p>
              </div>
              <div class="preview-match rounded-lg border border-line bg-panel p-2 sm:p-3">
                <p class="font-semibold text-mint">Nico</p>
                <p class="mt-1 text-muted">Sol</p>
              </div>
            </div>
          </div>
          <div class="relative min-w-0">
            <p class="mb-3 text-xs font-bold text-cyan">Final</p>
            <div class="preview-final rounded-lg border border-mint/45 bg-panel p-2 text-sm sm:p-3">
              <p class="font-semibold">Luna</p>
              <p class="mt-1 font-semibold">Nico</p>
            </div>
          </div>
        </div>
      </figure>
    </section>

    <section class="mt-10 sm:mt-14" aria-labelledby="how-title">
      <h2 id="how-title" class="mb-4 text-2xl font-extrabold tracking-tight sm:mb-6 sm:text-3xl">Así se juega</h2>
      <div class="grid gap-3 sm:grid-cols-3 sm:gap-4">
        <div class="panel">
          <h3 class="font-bold">Publica y comparte</h3>
          <p class="mt-2 text-sm leading-relaxed text-muted">Define el cupo de tu torneo y comparte el enlace con tu grupo.</p>
        </div>
        <div class="panel">
          <h3 class="font-bold">Apúntate con un clic</h3>
          <p class="mt-2 text-sm leading-relaxed text-muted">Elige un torneo abierto y reserva tu plaza con tu nombre de usuario.</p>
        </div>
        <div class="panel">
          <h3 class="font-bold">Sigue la llave</h3>
          <p class="mt-2 text-sm leading-relaxed text-muted">Empieza con quienes se inscribieron y sigue cada cruce hasta conocer al campeón.</p>
        </div>
      </div>
    </section>
  </div>
</template>

<style scoped>
.landing-hero {
  background: radial-gradient(ellipse at 88% 5%, rgb(var(--cyan) / .23), transparent 57%),
    radial-gradient(ellipse at 4% 98%, rgb(var(--mint) / .12), transparent 55%), rgb(var(--panel));
}
.landing-preview { box-shadow: 0 24px 52px -32px rgb(var(--cyan) / .6); }
.preview-rounds {
  --connector-half: .5rem;
  background: linear-gradient(rgb(var(--line) / .1) 1px, transparent 1px),
    linear-gradient(90deg, rgb(var(--line) / .1) 1px, transparent 1px), rgb(var(--canvas));
  background-size: 16px 16px;
}
.preview-match, .preview-final { position: relative; }
.preview-match::after, .preview-final::before {
  position: absolute;
  top: 50%;
  width: var(--connector-half);
  border-top: 1px solid rgb(var(--cyan) / .65);
  content: '';
}
.preview-match::after { left: 100%; }
.preview-final::before { right: 100%; }
.preview-branches::after {
  position: absolute;
  top: calc((100% - 1.25rem) / 4);
  bottom: calc((100% - 1.25rem) / 4);
  left: calc(100% + var(--connector-half));
  border-left: 1px solid rgb(var(--cyan) / .65);
  content: '';
}
@media (min-width: 640px) {
  .preview-rounds { --connector-half: 1rem; }
}
</style>
