// Test 1: Admin login and admin access
// Validates ADMIN role redirect and access to admin pages

describe('Admin Login and Admin Access', () => {
  beforeEach(() => {
    cy.clearLocalStorage();
  });

  it('should login as admin and redirect to /admin/banks', () => {
    cy.loginAsAdmin();
    
    // Assert URL is /admin/banks
    cy.url().should('include', '/admin/banks');
    
    // Assert admin-only UI element exists
    cy.get('[data-testid="admin-banks-header"]').should('be.visible');
    cy.contains('Question Banks').should('be.visible');
  });

  it('should allow admin to access runner page', () => {
    cy.loginAsAdmin();
    
    // Wait for redirect to admin page
    cy.url().should('include', '/admin/banks');
    
    // Visit runner page - admin should be allowed
    cy.visit('/runner/p1');
    cy.url().should('include', '/runner/p1');
    
    // Should see runner page content
    cy.contains('Question').should('be.visible');
  });

  it('should show admin navigation link', () => {
    cy.loginAsAdmin();
    
    // Should see Admin link in navigation
    cy.contains('Admin').should('be.visible');
    cy.contains('Runner').should('be.visible');
  });
});

