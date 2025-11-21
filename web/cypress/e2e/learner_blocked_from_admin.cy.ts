// Test 2: Learner blocked from admin
// Validates that LEARNER role cannot access admin routes

describe('Learner Blocked from Admin', () => {
  beforeEach(() => {
    cy.clearLocalStorage();
  });

  it('should login as learner and redirect to /runner/p1', () => {
    cy.loginAsLearner();
    
    // Assert URL is /runner/p1
    cy.url().should('include', '/runner/p1');
    
    // Should NOT see admin navigation
    cy.contains('Admin').should('not.exist');
  });

  it('should redirect learner from /admin/banks to /login with toast', () => {
    cy.loginAsLearner();
    
    // Wait for redirect to runner
    cy.url().should('include', '/runner/p1');
    
    // Try to access admin page directly
    cy.visit('/admin/banks');
    
    // Should see access denied toast
    cy.contains('Access denied. Admin role required.').should('be.visible');
    
    // Should redirect to login after toast timeout (2 seconds)
    cy.url({ timeout: 3000 }).should('include', '/login');
  });

  it('should not show admin navigation link for learner', () => {
    cy.loginAsLearner();
    
    // Should see Runner link but NOT Admin link
    cy.contains('Runner').should('be.visible');
    cy.contains('Admin').should('not.exist');
  });
});

