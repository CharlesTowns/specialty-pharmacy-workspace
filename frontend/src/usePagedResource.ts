import { useEffect, useState } from "react";

type Page<T> = { items: T[]; next_cursor: string | null };

/** Mount with a new key when the patient or search changes. Late results are discarded. */
export function usePagedResource<T extends { id: string }>(
  load: (cursor?: string) => Promise<Page<T>>,
) {
  const [items, setItems] = useState<T[]>([]);
  const [cursor, setCursor] = useState<string>();
  const [nextCursor, setNextCursor] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(false);
    load(cursor)
      .then((page) => {
        if (!active) return;
        setItems((previous) => [
          ...new Map(
            [...previous, ...page.items].map((item) => [item.id, item]),
          ).values(),
        ]);
        setNextCursor(page.items.length ? page.next_cursor : null);
        setLoading(false);
      })
      .catch(() => {
        if (active) {
          setError(true);
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [load, cursor, attempt]);
  return {
    items,
    loading,
    error,
    nextCursor,
    retry: () => setAttempt((n) => n + 1),
    loadMore: () => {
      if (nextCursor && !loading) setCursor(nextCursor);
    },
  };
}
