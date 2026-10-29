import Link from "next/link";

export default function SearchBar({ defaultValue = "" }: { defaultValue?: string }) {
  return (
    <form className="buscador" action="/buscar" method="get">
      <input
        type="search"
        name="q"
        defaultValue={defaultValue}
        placeholder="Buscar jugador por nombre..."
        minLength={2}
        required
      />
      <button type="submit">Buscar</button>
      <Link href="/jugadores">Ver todos</Link>
    </form>
  );
}
