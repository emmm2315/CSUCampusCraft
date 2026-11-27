package org.csucampuscraft.storefront.account;

public record ProfileForm(String displayName, String email, String phone) {
    public static ProfileForm from(AccountProfile profile) {
        if (profile == null) return new ProfileForm("", "", "");
        return new ProfileForm(
                profile.getDisplayName() == null ? "" : profile.getDisplayName(),
                profile.getEmail() == null ? "" : profile.getEmail(),
                profile.getPhone() == null ? "" : profile.getPhone()
        );
    }
}
