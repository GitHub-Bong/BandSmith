// Test 3: Part 1 run to result happy path
// Validates the core Part 1 flow + results view in MOCK mode

describe('Part 1 Run to Result Happy Path', () => {
  beforeEach(() => {
    cy.clearLocalStorage();
    cy.loginAsLearner();
  });

  it('should complete Part 1 run and view results', () => {
    // Step 1: Visit runner page
    cy.visit('/runner/p1');
    cy.url().should('include', '/runner/p1');

    // Step 2: Complete 3 questions
    // Question 1
    cy.get('[data-testid="question-1"]').should('be.visible');
    cy.get('[data-testid="record-button"]').click();
    cy.wait(1000); // Record for 1 second
    cy.get('[data-testid="stop-button"]').click();
    
    // Wait for upload and next question (should appear within ~2 seconds)
    cy.get('[data-testid="question-2"]', { timeout: 3000 }).should('be.visible');

    // Question 2
    cy.get('[data-testid="record-button"]').click();
    cy.wait(1000);
    cy.get('[data-testid="stop-button"]').click();
    
    // Wait for next question
    cy.get('[data-testid="question-3"]', { timeout: 3000 }).should('be.visible');

    // Question 3
    cy.get('[data-testid="record-button"]').click();
    cy.wait(1000);
    cy.get('[data-testid="stop-button"]').click();

    // Step 3: Wait for completion screen
    cy.get('[data-testid="part1-complete-header"]', { timeout: 3000 }).should('be.visible');
    cy.contains('Part 1 Complete!').should('be.visible');

    // Step 4: Click View Results button
    cy.get('[data-testid="view-results-button"]').should('be.visible').click();

    // Step 5: Verify results page
    cy.url().should('include', '/runs/').and('include', '/result');

    // Assert loading state appears first
    cy.get('[data-testid="results-loading"]', { timeout: 1000 }).should('be.visible');
    cy.contains('Evaluating your answers…').should('be.visible');

    // Wait for results to load (mock API completes in ~1s, polling every 2s)
    cy.get('[data-testid="results-header"]', { timeout: 5000 }).should('be.visible');
    cy.contains('Speaking Test Results').should('be.visible');

    // Assert at least one part card is rendered with scores
    cy.contains('Part 1').should('be.visible');

    // Assert scores are displayed (IELTS band scores 0-9)
    cy.contains('Fluency & Coherence').should('be.visible');
    cy.contains('Lexical Resource').should('be.visible');
    cy.contains('Grammar Range & Accuracy').should('be.visible');
    cy.contains('Pronunciation').should('be.visible');
    cy.contains('Overall').should('be.visible');

    // Assert scores are displayed (check for numeric values in IELTS range)
    // Find the Part 1 card by its heading, then check for scores within it
    cy.contains('Part 1').parent().within(() => {
      // Check that score values are displayed (should be numbers like 6.0, 6.5, 7.0, etc.)
      // Scores are displayed as large numbers in the score boxes
      cy.get('div').contains(/[0-9]\.[05]/).should('exist');
    });

    // Assert tips are displayed
    cy.contains('Tips for Improvement').should('be.visible');
    cy.contains('Part 1').parent().within(() => {
      cy.get('li').should('have.length.at.least', 1);
    });

    // Assert navigation button is present
    cy.contains('Back to Practice').should('be.visible');
  });

  it('should show overall band score on results page', () => {
    // Complete a run first (simplified - just navigate to results if we have a runId)
    // For this test, we'll assume a run was completed and we're viewing results
    cy.visit('/runner/p1');
    
    // Complete questions quickly
    for (let i = 0; i < 3; i++) {
      const questionNum = i + 1;
      
      // Wait for question to be visible
      cy.get(`[data-testid="question-${questionNum}"]`, { timeout: 3000 }).should('be.visible');
      
      // Click record button
      cy.get('[data-testid="record-button"]').should('be.visible').click();
      
      // Wait for button to change to stop-button
      cy.get('[data-testid="stop-button"]', { timeout: 2000 }).should('be.visible');
      
      // Record for 500ms
      cy.wait(500);
      
      // Click stop
      cy.get('[data-testid="stop-button"]').click();
      
      // Wait for upload and next question to appear (or completion screen for last question)
      if (questionNum < 3) {
        // Wait for next question to appear
        cy.get(`[data-testid="question-${questionNum + 1}"]`, { timeout: 3000 }).should('be.visible');
      } else {
        // Last question - wait for completion screen
        cy.get('[data-testid="part1-complete-header"]', { timeout: 3000 }).should('be.visible');
      }
    }

    // Wait for completion and click view results
    cy.get('[data-testid="view-results-button"]', { timeout: 5000 }).should('be.visible').click();
    
    // Wait for results
    cy.get('[data-testid="results-header"]', { timeout: 5000 }).should('be.visible');
    
    // Check for overall band score (should be displayed prominently)
    cy.contains('Overall Band Score').should('be.visible');
  });
});

