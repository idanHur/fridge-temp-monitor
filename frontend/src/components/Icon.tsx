// Small outline icons drawn on a 24 px grid. Always decorative: text carries the meaning.
const PATHS = {
  logo: 'M14 14.8V5a2 2 0 1 0-4 0v9.8a4 4 0 1 0 4 0ZM12 9v8',
  home: 'M4 11l8-7 8 7M6 10v10h12V10',
  upload: 'M12 16V4m0 0L7 9m5-5l5 5M4 20h16',
  report: 'M7 3h7l5 5v13H7zM14 3v5h5M10 13h6M10 17h6',
  settings: 'M4 7h10m4 0h2M4 17h4m4 0h8M16 5v4M10 15v4',
  problem: 'M12 3l10 18H2zM12 10v5m0 3v.1',
  warning: 'M12 8v5m0 3v.1M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z',
  no_data: 'M4 12h16M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z',
  ok: 'M8 12l3 3 5-6M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18Z',
  back: 'M15 5l-7 7 7 7',
}

export default function Icon({ name }: { name: keyof typeof PATHS }) {
  return (
    <svg className="icon" viewBox="0 0 24 24" aria-hidden="true">
      <path d={PATHS[name]} />
    </svg>
  )
}
