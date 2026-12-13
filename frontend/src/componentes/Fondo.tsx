/** Manchas de degradado detrás de los paneles. Decorativo. */
export function Fondo() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
      <div className="mancha -left-40 -top-40 size-[38rem] bg-violet-600" />
      <div className="mancha right-0 top-1/4 size-[32rem] bg-cyan-600 [animation-delay:-14s]" />
      <div className="mancha -bottom-52 left-1/3 size-[34rem] bg-indigo-700 [animation-delay:-27s]" />
    </div>
  );
}
