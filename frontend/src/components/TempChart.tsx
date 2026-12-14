import { CartesianGrid, Line, LineChart, ReferenceArea, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { Reading, Span, Unit } from '../api/types'
import { temperature, when } from '../format'
import { chartPoints, timeValue } from '../history'

const asText = (t: number) => when(new Date(t).toISOString())

export default function TempChart({ readings, gaps, limit, unit }: {
  readings: Reading[]
  gaps: Span[]
  limit: number // °C
  unit: Unit
}) {
  const points = chartPoints(readings, gaps, unit)
  if (!points.length) return <p>No temperatures in this period.</p>
  const shownLimit = unit === 'F' ? (limit * 9) / 5 + 32 : limit

  return (
    <figure className="chart">
      <figcaption>
        Temperature (°{unit}). Dashed red line: limit {temperature(limit, unit)}. Grey: no data.
      </figcaption>
      <ResponsiveContainer width="100%" height={240}>
        <LineChart data={points} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="#e4e7eb" vertical={false} />
          <XAxis dataKey="t" type="number" scale="time" domain={['dataMin', 'dataMax']}
            tickFormatter={(t: number) => asText(t).slice(0, 5)} minTickGap={32} />
          <YAxis width={36} domain={['auto', 'auto']} allowDecimals={false} />
          {gaps.map((g) => (
            <ReferenceArea key={g.start} x1={timeValue(g.start)} x2={timeValue(g.end)} fill="#8a939d" fillOpacity={0.2} />
          ))}
          <ReferenceLine y={shownLimit} stroke="#d03b3b" strokeDasharray="6 4" strokeWidth={2} ifOverflow="extendDomain" />
          <Tooltip
            labelFormatter={(t) => asText(Number(t))}
            formatter={(value) => [`${Number(value).toFixed(1)} °${unit}`, 'Temperature']}
          />
          <Line dataKey="value" stroke="#2a78d6" strokeWidth={2} dot={points.length <= 60}
            connectNulls={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </figure>
  )
}
