// Se muestra al instante mientras el servidor arma la página siguiente,
// así un click en el navbar siempre da una respuesta visible.
export default function Loading() {
  return (
    <div className="cargando" role="status">
      <span className="cargando-pelota" aria-hidden="true">
        ⚽
      </span>
      Cargando...
    </div>
  );
}
