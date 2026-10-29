// Foto de perfil redonda. Sin foto, muestra la inicial del username.
export default function Avatar({
  username,
  url,
  size = 32,
}: {
  username: string;
  url: string | null | undefined;
  size?: number;
}) {
  const estilo = { width: size, height: size, fontSize: size * 0.45 };

  if (url) {
    return <img className="avatar" src={url} alt={`Foto de ${username}`} style={estilo} />;
  }
  return (
    <span className="avatar avatar-inicial" style={estilo} aria-hidden="true">
      {username.charAt(0).toUpperCase()}
    </span>
  );
}
