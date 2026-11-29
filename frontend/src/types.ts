export interface Entry {
  id: number;
  title: string;
  category: string;
  created_at: string;
}

export interface NewEntryPayload {
  title: string;
  category: string;
}

export type UpdateEntryPayload = Partial<NewEntryPayload>;

export interface EntriesResponse {
  entries: Entry[];
}

export interface LoginResponse {
  token: string;
  username: string;
}

export interface StatsResponse {
  total_entries: number;
  total_words: number;
  by_category: Record<string, number>;
}
