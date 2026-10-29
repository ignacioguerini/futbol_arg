import LoginForm from "@/components/LoginForm";

export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ next?: string; error?: string }>;
}) {
  const { next, error } = await searchParams;

  return (
    <section className="panel" style={{ maxWidth: 420, marginTop: 30 }}>
      <h2>Iniciar sesión</h2>
      <LoginForm
        next={next ?? "/"}
        aviso={error === "confirmacion" ? "El link de confirmación no es válido o venció." : undefined}
      />
    </section>
  );
}
