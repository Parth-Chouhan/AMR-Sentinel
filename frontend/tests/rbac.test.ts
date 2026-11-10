import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  hasRole,
  isGlobalAdmin,
  isNetworkEpidemiologist,
  hasLaboratoryPermission,
  canUploadAst,
  canOverrideBaseline,
  canManageAlerts,
  canAdministerLaboratories,
} from "../src/lib/auth/rbac.js";
import { UserRole, LaboratoryPermission, UserWithMemberships } from "../src/types/api.js";

function createMockUser(
  role: UserRole,
  overrides?: Partial<UserWithMemberships>
): UserWithMemberships {
  return {
    id: "user-uuid-1",
    organization_id: "org-uuid-1",
    email: "user@hospital.org",
    full_name: "Dr. Analyst",
    role,
    is_active: true,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString(),
    memberships: [],
    ...overrides,
  };
}

describe("RBAC System Roles", () => {
  it("verifies global roles via hasRole", () => {
    const admin = createMockUser(UserRole.GLOBAL_ADMIN);
    const director = createMockUser(UserRole.LAB_DIRECTOR);
    const tech = createMockUser(UserRole.LAB_TECHNICIAN);

    assert.equal(hasRole(admin, [UserRole.GLOBAL_ADMIN]), true);
    assert.equal(hasRole(director, [UserRole.GLOBAL_ADMIN]), false);
    assert.equal(hasRole(director, [UserRole.LAB_DIRECTOR, UserRole.GLOBAL_ADMIN]), true);
    assert.equal(hasRole(tech, [UserRole.LAB_DIRECTOR]), false);
  });

  it("denies access to inactive users regardless of role", () => {
    const inactiveAdmin = createMockUser(UserRole.GLOBAL_ADMIN, { is_active: false });
    assert.equal(hasRole(inactiveAdmin, [UserRole.GLOBAL_ADMIN]), false);
    assert.equal(isGlobalAdmin(inactiveAdmin), false);
  });

  it("evaluates network epidemiologist scope correctly", () => {
    const epi = createMockUser(UserRole.NETWORK_EPIDEMIOLOGIST);
    const admin = createMockUser(UserRole.GLOBAL_ADMIN);
    const tech = createMockUser(UserRole.LAB_TECHNICIAN);

    assert.equal(isNetworkEpidemiologist(epi), true);
    assert.equal(isNetworkEpidemiologist(admin), true);
    assert.equal(isNetworkEpidemiologist(tech), false);
  });
});

describe("Laboratory Permissions Hierarchy", () => {
  const targetLabId = "lab-alpha-1";

  it("grants full access to GLOBAL_ADMIN across any laboratory", () => {
    const admin = createMockUser(UserRole.GLOBAL_ADMIN, { memberships: [] });
    assert.equal(hasLaboratoryPermission(admin, targetLabId, LaboratoryPermission.ADMIN), true);
    assert.equal(hasLaboratoryPermission(admin, targetLabId, LaboratoryPermission.INGEST_DATA), true);
    assert.equal(hasLaboratoryPermission(admin, targetLabId, LaboratoryPermission.READ_ONLY), true);
  });

  it("respects laboratory ADMIN permission hierarchy", () => {
    const user = createMockUser(UserRole.LAB_TECHNICIAN, {
      memberships: [
        {
          id: "m-1",
          user_id: "user-uuid-1",
          laboratory_id: targetLabId,
          permission_level: LaboratoryPermission.ADMIN,
          created_at: new Date().toISOString(),
        },
      ],
    });

    assert.equal(hasLaboratoryPermission(user, targetLabId, LaboratoryPermission.ADMIN), true);
    assert.equal(hasLaboratoryPermission(user, targetLabId, LaboratoryPermission.MANAGE_ALERTS), true);
    assert.equal(hasLaboratoryPermission(user, targetLabId, LaboratoryPermission.INGEST_DATA), true);
    assert.equal(hasLaboratoryPermission(user, targetLabId, LaboratoryPermission.READ_ONLY), true);
  });

  it("enforces INGEST_DATA permission boundaries", () => {
    const ingester = createMockUser(UserRole.LAB_TECHNICIAN, {
      memberships: [
        {
          id: "m-1",
          user_id: "user-uuid-1",
          laboratory_id: targetLabId,
          permission_level: LaboratoryPermission.INGEST_DATA,
          created_at: new Date().toISOString(),
        },
      ],
    });

    assert.equal(hasLaboratoryPermission(ingester, targetLabId, LaboratoryPermission.INGEST_DATA), true);
    assert.equal(hasLaboratoryPermission(ingester, targetLabId, LaboratoryPermission.READ_ONLY), true);
    assert.equal(hasLaboratoryPermission(ingester, targetLabId, LaboratoryPermission.MANAGE_ALERTS), false);
    assert.equal(hasLaboratoryPermission(ingester, targetLabId, LaboratoryPermission.ADMIN), false);
  });

  it("returns false for non-member laboratories", () => {
    const user = createMockUser(UserRole.LAB_TECHNICIAN, { memberships: [] });
    assert.equal(hasLaboratoryPermission(user, "unassigned-lab", LaboratoryPermission.READ_ONLY), false);
  });
});

describe("Capability & Module Access Matrix", () => {
  it("authorizes AST data ingestion", () => {
    const admin = createMockUser(UserRole.GLOBAL_ADMIN);
    const tech = createMockUser(UserRole.LAB_TECHNICIAN);
    const director = createMockUser(UserRole.LAB_DIRECTOR);

    assert.equal(canUploadAst(admin), true);
    assert.equal(canUploadAst(tech), true);
    assert.equal(canUploadAst(director), true);
  });

  it("authorizes baseline parameter override only for authorized leadership", () => {
    const admin = createMockUser(UserRole.GLOBAL_ADMIN);
    const director = createMockUser(UserRole.LAB_DIRECTOR);
    const epi = createMockUser(UserRole.NETWORK_EPIDEMIOLOGIST);
    const tech = createMockUser(UserRole.LAB_TECHNICIAN);

    assert.equal(canOverrideBaseline(admin), true);
    assert.equal(canOverrideBaseline(director), true);
    assert.equal(canOverrideBaseline(epi), true);
    assert.equal(canOverrideBaseline(tech), false);
  });

  it("authorizes alert lifecycle management", () => {
    const admin = createMockUser(UserRole.GLOBAL_ADMIN);
    const director = createMockUser(UserRole.LAB_DIRECTOR);
    const tech = createMockUser(UserRole.LAB_TECHNICIAN);

    assert.equal(canManageAlerts(admin), true);
    assert.equal(canManageAlerts(director), true);
    assert.equal(canManageAlerts(tech), false);
  });

  it("authorizes laboratory administration", () => {
    const admin = createMockUser(UserRole.GLOBAL_ADMIN);
    const director = createMockUser(UserRole.LAB_DIRECTOR);
    const tech = createMockUser(UserRole.LAB_TECHNICIAN);
    const epi = createMockUser(UserRole.NETWORK_EPIDEMIOLOGIST);

    assert.equal(canAdministerLaboratories(admin), true);
    assert.equal(canAdministerLaboratories(director), true);
    assert.equal(canAdministerLaboratories(tech), false);
    assert.equal(canAdministerLaboratories(epi), false);
  });
});

