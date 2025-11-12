export default function HomePage() {
  return (
    <div style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      flexDirection: 'column',
      gap: '1rem',
      fontFamily: 'system-ui'
    }}>
      <h1 style={{ color: '#6B46C1' }}>IELTS Runner</h1>
      <a href="/runner/p1" style={{
        color: 'white',
        background: '#6B46C1',
        padding: '0.75rem 1.25rem',
        borderRadius: '8px',
        textDecoration: 'none',
        fontWeight: 600
      }}>
        Go to Part 1
      </a>
    </div>
  );
}

