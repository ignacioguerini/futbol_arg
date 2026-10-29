import Link from "next/link";

export default function NotFound() {
  return (
    <>
      <p className="mensaje-centrado" style={{ marginTop: 30 }}>
        No encontramos lo que buscabas.
      </p>
      <Link href="/" className="btn-volver">
        ← Volver al inicio
      </Link>
    </>
  );
}
