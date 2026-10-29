import RegistroForm from "@/components/RegistroForm";

export default async function RegistroPage({
  searchParams,
}: {
  searchParams: Promise<{ next?: string }>;
}) {
  const { next } = await searchParams;

  return (
    <section className="panel" style={{ maxWidth: 420, marginTop: 30 }}>
      <h2>Crear cuenta</h2>
      <RegistroForm next={next ?? "/"} />
    </section>
  );
}
