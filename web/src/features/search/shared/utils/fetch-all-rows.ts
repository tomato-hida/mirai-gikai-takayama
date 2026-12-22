/** PostgREST が1回に返す行の上限（supabase/config.toml の max_rows）に合わせる */
export const FETCH_PAGE_SIZE = 1000;

type Page<T, E> = {
  data: T[] | null;
  error: E | null;
  /** 当たった行の全部の数（select の count: "exact"） */
  count: number | null;
};

/**
 * 高山市版: 当たった行を、上限で黙って切れないように、分けて全部取る。
 * fetchPage は、いつも同じ順（id など）で並べ、count: "exact" を付けて返すこと。
 * 誤りは、そのまま返す（表が無いときの扱いは、呼ぶ側が決める）。全部取れなければ投げる。
 */
export async function fetchAllRows<T, E>(
  fetchPage: (from: number, to: number) => PromiseLike<Page<T, E>>
): Promise<{ data: T[]; error: E | null }> {
  const rows: T[] = [];
  for (;;) {
    const page = await fetchPage(
      rows.length,
      rows.length + FETCH_PAGE_SIZE - 1
    );
    if (page.error) return { data: [], error: page.error };
    if (page.count === null) throw new Error("Search row count is missing");
    const data = page.data ?? [];
    rows.push(...data);
    if (rows.length >= page.count) return { data: rows, error: null };
    if (data.length === 0) {
      throw new Error(
        `Search rows were cut off: ${rows.length} of ${page.count}`
      );
    }
  }
}
