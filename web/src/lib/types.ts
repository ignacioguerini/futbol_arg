export type Player = {
  id: number;
  name: string;
  nationality: string;
  age: number;
  position: string;
  club: string;
  photo_url: string | null;
  bio: string | null;
  // Solo vienen al leer de la vista players_with_rating
  // (ver supabase/05_promedio_en_listados.sql). Sin reseñas, avg_rating es null.
  avg_rating?: number | null;
  reviews?: number;
};

export type Review = {
  id: number;
  player_id: number;
  user_id: string;
  rating: number;
  description: string | null;
  created_at: string;
  profiles: { username: string; avatar_url: string | null } | null;
};

// Filas de las vistas de votos y reputación (ver supabase/02_votos_y_reputacion.sql).
export type VoteCount = { review_id: number; up: number; down: number };
export type Reputation = { user_id: string; up: number; down: number; weight: number };
export type RatingStats = {
  player_id: number;
  reviews: number;
  simple_avg: number;
  weighted_avg: number;
};

export type ClubCount = {
  name: string;
  logo_url: string | null;
  players: number;
};

// Estado que devuelven las Server Actions a los formularios (useActionState).
export type AuthState = {
  error?: string;
  info?: string;
  values?: { username?: string; email?: string };
};

export type ResenaState = {
  error?: string;
  ok?: boolean;
  values?: { rating: string; description: string };
};

export type AvatarState = {
  error?: string;
  ok?: boolean;
};
