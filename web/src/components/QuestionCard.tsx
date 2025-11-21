// QuestionCard component - displays one question

interface QuestionCardProps {
  question: string;
  questionNumber: number;
  totalQuestions: number;
  'data-testid'?: string;
}

export function QuestionCard({ question, questionNumber, totalQuestions, 'data-testid': testId }: QuestionCardProps) {
  return (
    <div 
      data-testid={testId}
      style={{
      background: 'white',
      borderRadius: '12px',
      padding: '2rem',
      boxShadow: '0 2px 8px rgba(0, 0, 0, 0.1)',
      marginBottom: '2rem',
      textAlign: 'center',
    }}>
      <div style={{
        color: '#053365',
        fontSize: '0.875rem',
        fontWeight: '600',
        marginBottom: '0.5rem',
      }}>
        Question {questionNumber} of {totalQuestions}
      </div>
      <div style={{
        color: '#1F2937',
        fontSize: '1.5rem',
        fontWeight: '600',
        lineHeight: '1.6',
      }}>
        {question}
      </div>
    </div>
  );
}

