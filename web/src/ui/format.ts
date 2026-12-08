export const pct = (x: number, d = 0) => `${(100 * x).toFixed(d)}%`;
export const fixed = (x: number, d = 1) => x.toLocaleString("en-GB", { minimumFractionDigits: d, maximumFractionDigits: d });
