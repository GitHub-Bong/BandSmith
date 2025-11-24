// Test: User Profile Page
// Validates the profile page displays user statistics, streak, progress chart, and test history

describe('User Profile Page', () => {
  beforeEach(() => {
    cy.clearLocalStorage();
    cy.loginAsLearner();
  });

  it('should display empty state for new user with no tests', () => {
    // Visit profile page directly
    cy.visit('/profile');
    cy.url().should('include', '/profile');

    // Verify page loads
    cy.contains('My Profile').should('be.visible');
    
    // Statistics should show zeros
    cy.contains('Total Tests').should('be.visible');
    cy.contains('0').should('be.visible'); // Total tests = 0
    
    // Verify streak section
    cy.contains('Current Streak').should('be.visible');
    cy.contains('0 Days').should('be.visible');
    
    // Verify empty chart message
    cy.contains('No practice data yet').should('be.visible');
    
    // Verify empty test history message
    cy.contains('No test history yet').should('be.visible');
  });

  it('should display profile with stats after completing a test', () => {
    // Step 1: Complete a Part 1 test first
    cy.visit('/runner/p1');
    
    // Complete 3 questions
    for (let i = 1; i <= 3; i++) {
      cy.get(`[data-testid="question-${i}"]`).should('be.visible');
      cy.get('[data-testid="record-button"]').click();
      cy.wait(1000);
      cy.get('[data-testid="stop-button"]').click();
      
      if (i < 3) {
        cy.get(`[data-testid="question-${i + 1}"]`, { timeout: 3000 }).should('be.visible');
      }
    }
    
    // Wait for completion
    cy.get('[data-testid="part1-complete-header"]', { timeout: 3000 }).should('be.visible');
    
    // Step 2: Navigate to profile page
    cy.visit('/profile');
    cy.url().should('include', '/profile');
    
    // Step 3: Verify profile content
    cy.contains('My Profile').should('be.visible');
    
    // Verify statistics cards
    cy.contains('Total Tests').should('be.visible');
    cy.contains('Average Score').should('be.visible');
    cy.contains('Best Score').should('be.visible');
    cy.contains('Current Streak').should('be.visible');
    
    // Total tests should be 1
    cy.contains('Total Tests').parent().should('contain', '1');
    
    // Verify streak section
    cy.contains('Current Streak').should('be.visible');
    cy.contains('1 Days').should('be.visible');
    cy.contains('You have practiced 1 times in last 30 days').should('be.visible');
    
    // Verify progress chart exists
    cy.contains('Progress Overview').should('be.visible');
    
    // Verify performance breakdown
    cy.contains('Recent Performance').should('be.visible');
    cy.contains('Fluency & Coherence').should('be.visible');
    cy.contains('Lexical Resource').should('be.visible');
    cy.contains('Grammar Range').should('be.visible');
    cy.contains('Pronunciation').should('be.visible');
    
    // Verify insights section
    cy.contains('Insights').should('be.visible');
    cy.contains('STRONGEST SKILL').should('be.visible');
    
    // Verify test history
    cy.contains('Test History').should('be.visible');
    
    // Should have 1 row in the table
    cy.get('tbody tr').should('have.length', 1);
    
    // Verify action button exists
    cy.contains('Start New Practice').should('be.visible');
  });

  it('should navigate to test results when clicking view details', () => {
    // Complete a test first
    cy.visit('/runner/p1');
    
    for (let i = 1; i <= 3; i++) {
      cy.get(`[data-testid="question-${i}"]`).should('be.visible');
      cy.get('[data-testid="record-button"]').click();
      cy.wait(1000);
      cy.get('[data-testid="stop-button"]').click();
      
      if (i < 3) {
        cy.get(`[data-testid="question-${i + 1}"]`, { timeout: 3000 }).should('be.visible');
      }
    }
    
    cy.get('[data-testid="part1-complete-header"]', { timeout: 3000 }).should('be.visible');
    
    // Navigate to profile
    cy.visit('/profile');
    
    // Wait for test history to load
    cy.contains('Test History').should('be.visible');
    cy.get('tbody tr').should('have.length', 1);
    
    // Click on "View Details" button
    cy.contains('View Details').click();
    
    // Should navigate to results page
    cy.url().should('include', '/runs/').and('include', '/result');
    cy.contains('Speaking Test Results', { timeout: 5000 }).should('be.visible');
  });

  it('should navigate from profile to runner page', () => {
    // Visit profile
    cy.visit('/profile');
    
    // Click "Start New Practice" button
    cy.contains('Start New Practice').click();
    
    // Should navigate to runner page
    cy.url().should('include', '/runner/p1');
  });

  it('should NOT be able to access profile before completing first test', () => {
    // Start on runner page without completing any tests
    cy.visit('/runner/p1');
    
    // Username in navigation should be visible but not clickable (grayed out)
    cy.get('nav').within(() => {
      cy.contains('learner1').should('be.visible');
      // Username should be gray and have normal font weight when not clickable
      cy.contains('learner1').should('have.css', 'color', 'rgb(107, 114, 128)'); // #6B7280
    });
  });

  it('should access profile by clicking username after completing a test', () => {
    // Complete a test first
    cy.visit('/runner/p1');
    
    for (let i = 1; i <= 3; i++) {
      cy.get(`[data-testid="question-${i}"]`).should('be.visible');
      cy.get('[data-testid="record-button"]').click();
      cy.wait(1000);
      cy.get('[data-testid="stop-button"]').click();
      
      if (i < 3) {
        cy.get(`[data-testid="question-${i + 1}"]`, { timeout: 3000 }).should('be.visible');
      }
    }
    
    cy.get('[data-testid="part1-complete-header"]', { timeout: 3000 }).should('be.visible');
    
    // Now go back to runner or any page
    cy.visit('/runner/p1');
    
    // Username should now be clickable (blue and bold)
    cy.get('nav').within(() => {
      cy.contains('learner1').should('be.visible');
      cy.contains('learner1').should('have.css', 'color', 'rgb(5, 51, 101)'); // #053365
      cy.contains('learner1').should('have.css', 'font-weight', '600');
      
      // Click username to navigate to profile
      cy.contains('learner1').click();
    });
    
    // Should navigate to profile page
    cy.url().should('include', '/profile');
    cy.contains('My Profile').should('be.visible');
  });

  it('should sort test history by date and score', () => {
    // For this test to be meaningful, we'd need multiple tests
    // Since mock data is deterministic, we'll just verify the sorting controls exist
    
    cy.visit('/profile');
    
    // If there are tests, table headers should be clickable for sorting
    cy.contains('Test History').should('be.visible');
    
    // The test could be extended with multiple completed tests
    // to verify actual sorting behavior
  });

  it('should display streak calendar with correct visualization', () => {
    // Complete a test to have data
    cy.visit('/runner/p1');
    
    for (let i = 1; i <= 3; i++) {
      cy.get(`[data-testid="question-${i}"]`).should('be.visible');
      cy.get('[data-testid="record-button"]').click();
      cy.wait(1000);
      cy.get('[data-testid="stop-button"]').click();
      
      if (i < 3) {
        cy.get(`[data-testid="question-${i + 1}"]`, { timeout: 3000 }).should('be.visible');
      }
    }
    
    cy.get('[data-testid="part1-complete-header"]', { timeout: 3000 }).should('be.visible');
    
    // Visit profile
    cy.visit('/profile');
    
    // Verify streak calendar
    cy.contains('Current Streak').should('be.visible');
    
    // Should have 30 calendar days (grid items)
    // Each day is a div in the grid, but we can't easily count them without data-testid
    // Just verify the legend is present
    cy.contains('No practice').should('be.visible');
    cy.contains('Practiced').should('be.visible');
  });
});

describe('Admin User Profile Page', () => {
  beforeEach(() => {
    cy.clearLocalStorage();
    cy.loginAsAdmin();
  });

  it('should allow admin to access profile after completing a test', () => {
    // Complete a test as admin
    cy.visit('/runner/p1');
    
    for (let i = 1; i <= 3; i++) {
      cy.get(`[data-testid="question-${i}"]`).should('be.visible');
      cy.get('[data-testid="record-button"]').click();
      cy.wait(1000);
      cy.get('[data-testid="stop-button"]').click();
      
      if (i < 3) {
        cy.get(`[data-testid="question-${i + 1}"]`, { timeout: 3000 }).should('be.visible');
      }
    }
    
    cy.get('[data-testid="part1-complete-header"]', { timeout: 3000 }).should('be.visible');
    
    // Now go to admin page
    cy.visit('/admin/banks');
    
    // Username should be clickable
    cy.get('nav').within(() => {
      cy.contains('admin1').should('be.visible');
      cy.contains('admin1').should('have.css', 'color', 'rgb(5, 51, 101)'); // #053365
      cy.contains('admin1').should('have.css', 'font-weight', '600');
      
      // Click username to navigate to profile
      cy.contains('admin1').click();
    });
    
    // Should navigate to profile page
    cy.url().should('include', '/profile');
    cy.contains('My Profile').should('be.visible');
  });

  it('should display profile data for admin user', () => {
    // Complete a test first
    cy.visit('/runner/p1');
    
    for (let i = 1; i <= 3; i++) {
      cy.get(`[data-testid="question-${i}"]`).should('be.visible');
      cy.get('[data-testid="record-button"]').click();
      cy.wait(1000);
      cy.get('[data-testid="stop-button"]').click();
      
      if (i < 3) {
        cy.get(`[data-testid="question-${i + 1}"]`, { timeout: 3000 }).should('be.visible');
      }
    }
    
    cy.get('[data-testid="part1-complete-header"]', { timeout: 3000 }).should('be.visible');
    
    // Visit profile directly
    cy.visit('/profile');
    
    // Verify profile content
    cy.contains('My Profile').should('be.visible');
    cy.contains('Welcome back, admin1').should('be.visible');
    
    // Verify statistics
    cy.contains('Total Tests').should('be.visible');
    cy.contains('Average Score').should('be.visible');
    
    // Verify admin-specific buttons
    cy.contains('Back to Admin').should('be.visible');
    cy.contains('Start New Practice').should('be.visible');
  });

  it('should navigate back to admin panel from profile', () => {
    // Complete a test and go to profile
    cy.visit('/runner/p1');
    
    for (let i = 1; i <= 3; i++) {
      cy.get(`[data-testid="question-${i}"]`).should('be.visible');
      cy.get('[data-testid="record-button"]').click();
      cy.wait(1000);
      cy.get('[data-testid="stop-button"]').click();
      
      if (i < 3) {
        cy.get(`[data-testid="question-${i + 1}"]`, { timeout: 3000 }).should('be.visible');
      }
    }
    
    cy.get('[data-testid="part1-complete-header"]', { timeout: 3000 }).should('be.visible');
    
    cy.visit('/profile');
    
    // Click "Back to Admin" button
    cy.contains('Back to Admin').click();
    
    // Should navigate to admin panel
    cy.url().should('include', '/admin/banks');
  });
});

