import { UserRole, LaboratoryPermission, UserWithMemberships, User } from "@/types/api";

/**
 * Check if the user possesses one of the allowed global system roles.
 */
export function hasRole(user: User | UserWithMemberships | null, allowedRoles: UserRole[]): boolean {
  if (!user || !user.is_active) {
    return false;
  }
  return allowedRoles.includes(user.role as UserRole);
}

/**
 * Check if user is a Global Administrator.
 */
export function isGlobalAdmin(user: User | UserWithMemberships | null): boolean {
  return hasRole(user, [UserRole.GLOBAL_ADMIN]);
}

/**
 * Check if user is an Epidemiologist with cross-lab organization scope.
 */
export function isNetworkEpidemiologist(user: User | UserWithMemberships | null): boolean {
  return hasRole(user, [UserRole.NETWORK_EPIDEMIOLOGIST, UserRole.GLOBAL_ADMIN]);
}

/**
 * Check if user has a specific laboratory permission level in a designated laboratory.
 * Global admins and network epidemiologists inherit broad administrative or analytical access.
 */
export function hasLaboratoryPermission(
  user: UserWithMemberships | null,
  laboratoryId: string,
  requiredPermission: LaboratoryPermission
): boolean {
  if (!user || !user.is_active) {
    return false;
  }

  // Global Admin bypasses lab-level restrictions
  if (user.role === UserRole.GLOBAL_ADMIN) {
    return true;
  }

  // Find membership for this laboratory
  const membership = user.memberships?.find((m) => m.laboratory_id === laboratoryId);
  if (!membership) {
    return false;
  }

  const userPerm = membership.permission_level;

  // ADMIN grants all laboratory privileges
  if (userPerm === LaboratoryPermission.ADMIN) {
    return true;
  }

  // Hierarchy check
  switch (requiredPermission) {
    case LaboratoryPermission.READ_ONLY:
      return true; // Any membership satisfies READ_ONLY
    case LaboratoryPermission.INGEST_DATA:
      return userPerm === LaboratoryPermission.INGEST_DATA;
    case LaboratoryPermission.MANAGE_ALERTS:
      return userPerm === LaboratoryPermission.MANAGE_ALERTS;
    case LaboratoryPermission.ADMIN:
      return false;
    default:
      return false;
  }
}

/**
 * Check whether user can upload/ingest AST observations.
 */
export function canUploadAst(user: UserWithMemberships | null, laboratoryId?: string): boolean {
  if (!user || !user.is_active) {
    return false;
  }
  if (user.role === UserRole.GLOBAL_ADMIN) {
    return true;
  }
  if (laboratoryId) {
    return hasLaboratoryPermission(user, laboratoryId, LaboratoryPermission.INGEST_DATA);
  }
  // If no specific lab is passed, check if they have INGEST_DATA on any lab or are LAB_DIRECTOR / LAB_TECHNICIAN
  if (user.role === UserRole.LAB_DIRECTOR || user.role === UserRole.LAB_TECHNICIAN) {
    return true;
  }
  return user.memberships?.some(
    (m) => m.permission_level === LaboratoryPermission.INGEST_DATA || m.permission_level === LaboratoryPermission.ADMIN
  ) ?? false;
}

/**
 * Check whether user can override baseline parameters.
 * Only LAB_DIRECTOR, NETWORK_EPIDEMIOLOGIST, and GLOBAL_ADMIN have authority to override baselines.
 */
export function canOverrideBaseline(user: UserWithMemberships | null): boolean {
  return hasRole(user, [
    UserRole.GLOBAL_ADMIN,
    UserRole.NETWORK_EPIDEMIOLOGIST,
    UserRole.LAB_DIRECTOR,
  ]);
}

/**
 * Check whether user can manage/resolve surveillance alerts.
 */
export function canManageAlerts(user: UserWithMemberships | null, laboratoryId?: string): boolean {
  if (!user || !user.is_active) {
    return false;
  }
  if (user.role === UserRole.GLOBAL_ADMIN || user.role === UserRole.NETWORK_EPIDEMIOLOGIST || user.role === UserRole.LAB_DIRECTOR) {
    return true;
  }
  if (laboratoryId) {
    return hasLaboratoryPermission(user, laboratoryId, LaboratoryPermission.MANAGE_ALERTS);
  }
  return user.memberships?.some(
    (m) => m.permission_level === LaboratoryPermission.MANAGE_ALERTS || m.permission_level === LaboratoryPermission.ADMIN
  ) ?? false;
}

/**
 * Check whether user can administer laboratories and organization settings.
 */
export function canAdministerLaboratories(user: UserWithMemberships | null): boolean {
  return hasRole(user, [UserRole.GLOBAL_ADMIN, UserRole.LAB_DIRECTOR]);
}

