// BandSmith Logo Component
// Logo image with optional text

interface BandSmithLogoProps {
  size?: 'small' | 'medium' | 'large';
  showText?: boolean;
}

export function BandSmithLogo({ size = 'medium', showText = true }: BandSmithLogoProps) {
  const sizes = {
    small: { icon: 24, text: '0.875rem' },
    medium: { icon: 32, text: '1.125rem' },
    large: { icon: 48, text: '1.5rem' },
  };

  const { icon: iconSize, text: textSize } = sizes[size];

  return (
    <div style={{
      display: 'flex',
      alignItems: 'center',
      gap: '0.75rem',
    }}>
      {/* Logo Image */}
      <img 
        src="/logo.png" 
        alt="Logo" 
        width={iconSize} 
        height={iconSize}
        style={{ 
          objectFit: 'contain',
          display: 'block',
        }}
      />
      
      {/* BandSmith Text */}
      {showText && (
        <div style={{
          display: 'flex',
          flexDirection: 'column',
          lineHeight: '1.2',
        }}>
          <span style={{
            color: '#053365',
            fontWeight: '700',
            fontSize: textSize,
          }}>
            BandSmith
          </span>
        </div>
      )}
    </div>
  );
}

