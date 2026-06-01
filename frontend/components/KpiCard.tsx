interface Props {
  label: string;
  value: string;
  delta?: string;
  up?: boolean;
}

export default function KpiCard({ label, value, delta, up = true }: Props) {
  return (
    <div className="card">
      <div className="text-xs uppercase tracking-wide text-slate-400">{label}</div>
      <div className="text-3xl font-bold mt-1">{value}</div>
      {delta && (
        <div className={up ? "text-green-400 text-sm" : "text-red-400 text-sm"}>
          {up ? "▲" : "▼"} {delta}
        </div>
      )}
    </div>
  );
}
