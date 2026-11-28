package org.csucampuscraft.storefront.account;

import java.nio.charset.StandardCharsets;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import org.csucampuscraft.storefront.auth.CustomerWriteGuard;
import org.csucampuscraft.storefront.auth.SessionIdentity;
import org.csucampuscraft.storefront.auth.StoreUser;
import org.csucampuscraft.storefront.foundation.security.PasswordService;
import org.csucampuscraft.storefront.foundation.validation.InputChecks;
import org.csucampuscraft.storefront.foundation.web.BusinessException;
import org.springframework.dao.ConcurrencyFailureException;
import org.springframework.dao.DataAccessException;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.util.MultiValueMap;

/** FR-U-03 profile editing, FR-U-04 password rotation, and customer address book. */
@Service
public class AccountService {
    private static final int MAX_ADDRESSES = 10;
    private static final String CONTACT_PHONE_PATTERN = "^[0-9+()\\s-]{5,30}$";
    private final CustomerWriteGuard customers;
    private final AccountMapper accounts;
    private final PasswordService passwords;

    public AccountService(CustomerWriteGuard customers, AccountMapper accounts, PasswordService passwords) {
        this.customers = customers;
        this.accounts = accounts;
        this.passwords = passwords;
    }

    @Transactional(readOnly = true)
    public AccountProfile readProfile(long userId) {
        AccountProfile profile = accounts.selectProfile(userId);
        if (profile == null) {
            throw new BusinessException(HttpStatus.NOT_FOUND, "ACCOUNT_NOT_FOUND", "未找到当前顾客资料。");
        }
        return profile;
    }

    @Transactional(readOnly = true)
    public long countOrders(long userId) {
        return accounts.countOrders(userId);
    }

    @Transactional(isolation = Isolation.READ_COMMITTED)
    public StoreUser updateProfile(SessionIdentity actor, MultiValueMap<String, String> parameters) {
        try {
            StoreUser locked = customers.lock(actor);
            long userId = locked.getId();
            Map<String, String> errors = new LinkedHashMap<>();
            String displayName = checkedRequired(parameters, "displayName", 50, errors);
            String email = checkedOptional(parameters, "email", 100, errors);
            if (!email.isEmpty() && !email.matches("^[^\\s@]+@[^\\s@]+\\.[^\\s@]+$")) {
                errors.put("email", "请输入格式正确的电子邮箱，或留空。");
            }
            String phone = checkedOptional(parameters, "phone", 30, errors);
            if (!phone.isEmpty() && !phone.matches(CONTACT_PHONE_PATTERN)) {
                errors.put("phone", "请输入合法的联系电话（数字、空格或短横线），或留空。");
            }
            if (!errors.isEmpty()) {
                throw new BusinessException(HttpStatus.BAD_REQUEST, "INVALID_PROFILE_FIELDS",
                        "请检查并修正个人资料。", errors);
            }
            String normalizedEmail = email.isEmpty() ? null : email;
            String normalizedPhone = phone.isEmpty() ? null : phone;
            AccountProfile existing = accounts.selectProfile(userId);
            if (existing != null
                    && Objects.equals(existing.getDisplayName(), displayName)
                    && Objects.equals(existing.getEmail(), normalizedEmail)
                    && Objects.equals(existing.getPhone(), normalizedPhone)) {
                return locked;
            }
            if (accounts.updateProfile(userId, displayName, normalizedEmail, normalizedPhone,
                    locked.getUpdatedAt()) != 1) {
                throw conflict("PROFILE_WRITE_CONFLICT", "资料已变化，请刷新页面后重试。");
            }
            StoreUser refreshed = accounts.selectUserIdentity(userId);
            if (refreshed == null) throw conflict("PROFILE_WRITE_CONFLICT", "未能重新读取更新后的身份信息。");
            return refreshed;
        } catch (DataIntegrityViolationException | ConcurrencyFailureException failed) {
            throw conflict("PROFILE_WRITE_CONFLICT", "个人资料更新冲突，请刷新后重试。");
        }
    }

    /** FR-U-04: verifies old password, validates complexity, updates BCrypt(10) hash and advances authStamp. */
    @Transactional(isolation = Isolation.READ_COMMITTED)
    public void changePassword(SessionIdentity actor, MultiValueMap<String, String> parameters) {
        try {
            StoreUser guardUser = customers.lock(actor);
            StoreUser current = accounts.selectUserWithHashForUpdate(guardUser.getId());
            if (current == null || current.getPasswordHash() == null) {
                throw conflict("PASSWORD_WRITE_CONFLICT", "当前账号状态不可修改密码，请重新登录。");
            }
            Map<String, String> errors = new LinkedHashMap<>();
            String currentPassword = singleRaw(parameters, "currentPassword", errors);
            String newPassword = singleRaw(parameters, "newPassword", errors);
            String confirmPassword = singleRaw(parameters, "confirmPassword", errors);
            if (currentPassword == null || currentPassword.isEmpty()) {
                errors.putIfAbsent("currentPassword", "请输入当前密码。");
            }
            validateNewPassword(newPassword, confirmPassword, errors);
            if (!errors.isEmpty()) {
                throw new BusinessException(HttpStatus.BAD_REQUEST, "INVALID_PASSWORD_FIELDS",
                        "请按要求检查密码输入。", errors);
            }
            if (!passwords.matches(currentPassword, current.getPasswordHash())) {
                throw new BusinessException(HttpStatus.BAD_REQUEST, "CURRENT_PASSWORD_MISMATCH",
                        "当前密码不正确，密码未修改。", Map.of("currentPassword", "当前密码不正确。"));
            }
            if (currentPassword.equals(newPassword)) {
                throw new BusinessException(HttpStatus.BAD_REQUEST, "PASSWORD_UNCHANGED",
                        "新密码不能与当前密码相同。", Map.of("newPassword", "新密码不能与当前密码相同。"));
            }
            String hashed = passwords.hash(newPassword);
            if (accounts.updatePassword(current.getId(), hashed, current.getUpdatedAt()) != 1) {
                throw conflict("PASSWORD_WRITE_CONFLICT", "密码修改未能完成，请重试。");
            }
        } catch (DataIntegrityViolationException | ConcurrencyFailureException failed) {
            throw conflict("PASSWORD_WRITE_CONFLICT", "密码修改发生冲突，请重试。");
        }
    }

    @Transactional(readOnly = true)
    public List<UserAddress> listAddressesSafe(long userId) {
        try {
            return accounts.selectAddresses(userId);
        } catch (DataAccessException ignored) {
            return List.of();
        }
    }

    @Transactional(readOnly = true)
    public List<UserAddress> listAddresses(long userId) {
        return accounts.selectAddresses(userId);
    }

    @Transactional(readOnly = true)
    public UserAddress findOwnedAddress(long userId, long addressId) {
        return accounts.selectAddressById(addressId, userId);
    }

    @Transactional(isolation = Isolation.READ_COMMITTED)
    public void addAddress(SessionIdentity actor, MultiValueMap<String, String> parameters) {
        try {
            long userId = customers.lock(actor).getId();
            Map<String, String> errors = new LinkedHashMap<>();
            String label = checkedOptional(parameters, "label", 20, errors);
            if (label.isEmpty()) label = "校园常用";
            String receiverName = checkedRequired(parameters, "receiverName", 50, errors);
            String receiverPhone = checkedRequired(parameters, "receiverPhone", 30, errors);
            if (!receiverPhone.isEmpty() && !receiverPhone.matches(CONTACT_PHONE_PATTERN)) {
                errors.put("receiverPhone", "请输入 5–30 位合法的联系电话（数字、加号、圆括号、空格或短横线）。");
            }
            String receiverAddress = checkedRequired(parameters, "receiverAddress", 255, errors);
            boolean makeDefault = "true".equalsIgnoreCase(parameters.getFirst("defaultAddress"))
                    || "on".equalsIgnoreCase(parameters.getFirst("defaultAddress"));
            if (!errors.isEmpty()) {
                throw new BusinessException(HttpStatus.BAD_REQUEST, "INVALID_ADDRESS_FIELDS",
                        "请检查收货地址各字段输入。", errors);
            }
            long existingCount = accounts.countAddresses(userId);
            if (existingCount >= MAX_ADDRESSES) {
                throw conflict("ADDRESS_LIMIT_EXCEEDED", "每位顾客最多保存 10 条常用收货地址，请先删除不再使用的地址。");
            }
            boolean shouldDefault = makeDefault || existingCount == 0;
            if (shouldDefault) {
                accounts.clearDefaultAddresses(userId);
            }
            UserAddress entity = new UserAddress();
            entity.setUserId(userId);
            entity.setLabel(label);
            entity.setReceiverName(receiverName);
            entity.setReceiverPhone(receiverPhone);
            entity.setReceiverAddress(receiverAddress);
            entity.setDefaultAddress(shouldDefault);
            if (accounts.insertAddress(entity) != 1 || entity.getId() == null) {
                throw conflict("ADDRESS_WRITE_CONFLICT", "保存收货地址失败，请重试。");
            }
        } catch (DataIntegrityViolationException | ConcurrencyFailureException failed) {
            throw conflict("ADDRESS_WRITE_CONFLICT", "收货地址数据已变化，请刷新后重试。");
        }
    }

    @Transactional(isolation = Isolation.READ_COMMITTED)
    public void makeDefaultAddress(SessionIdentity actor, long addressId) {
        try {
            long userId = customers.lock(actor).getId();
            UserAddress owned = accounts.selectAddressById(addressId, userId);
            if (owned == null) {
                throw new BusinessException(HttpStatus.NOT_FOUND, "ADDRESS_NOT_FOUND", "未找到该收货地址。");
            }
            if (owned.isDefaultAddress()) return;
            accounts.clearDefaultAddresses(userId);
            if (accounts.markDefaultAddress(addressId, userId) != 1) {
                throw conflict("ADDRESS_WRITE_CONFLICT", "默认地址未能更新，请刷新后重试。");
            }
        } catch (DataIntegrityViolationException | ConcurrencyFailureException failed) {
            throw conflict("ADDRESS_WRITE_CONFLICT", "默认地址更新失败，请刷新后重试。");
        }
    }

    @Transactional(isolation = Isolation.READ_COMMITTED)
    public void removeAddress(SessionIdentity actor, long addressId) {
        try {
            long userId = customers.lock(actor).getId();
            UserAddress owned = accounts.selectAddressById(addressId, userId);
            if (owned == null) {
                throw new BusinessException(HttpStatus.NOT_FOUND, "ADDRESS_NOT_FOUND", "未找到该收货地址。");
            }
            if (accounts.deleteAddress(addressId, userId) != 1) {
                throw conflict("ADDRESS_WRITE_CONFLICT", "删除地址未能完成，请刷新后重试。");
            }
            if (owned.isDefaultAddress()) {
                List<UserAddress> remaining = accounts.selectAddresses(userId);
                if (!remaining.isEmpty()) {
                    accounts.markDefaultAddress(remaining.get(0).getId(), userId);
                }
            }
        } catch (DataIntegrityViolationException | ConcurrencyFailureException failed) {
            throw conflict("ADDRESS_WRITE_CONFLICT", "删除地址发生冲突，请刷新后重试。");
        }
    }

    private static void validateNewPassword(String newPassword, String confirmPassword,
                                            Map<String, String> errors) {
        if (newPassword == null || newPassword.isEmpty()) {
            errors.put("newPassword", "请输入新密码（8–32 个字符，含字母/数字/符号中至少两类）。");
        } else {
            int cpCount = newPassword.codePointCount(0, newPassword.length());
            int byteLen = newPassword.getBytes(StandardCharsets.UTF_8).length;
            boolean hasWhitespace = newPassword.codePoints().anyMatch(Character::isWhitespace);
            boolean hasLetter = newPassword.codePoints().anyMatch(Character::isLetter);
            boolean hasDigit = newPassword.codePoints().anyMatch(Character::isDigit);
            boolean hasSymbol = newPassword.codePoints().anyMatch(c -> !Character.isLetterOrDigit(c) && !Character.isWhitespace(c));
            int categories = (hasLetter ? 1 : 0) + (hasDigit ? 1 : 0) + (hasSymbol ? 1 : 0);
            if (cpCount < 8 || cpCount > 32 || byteLen > 72 || hasWhitespace || categories < 2) {
                errors.put("newPassword", "新密码须为 8–32 个非空白字符（UTF-8 不超 72 字节），且至少包含字母、数字、符号中的两类。");
            }
        }
        if (confirmPassword == null || confirmPassword.isEmpty()) {
            errors.put("confirmPassword", "请再次输入确认密码。");
        } else if (newPassword != null && !newPassword.equals(confirmPassword)) {
            errors.put("confirmPassword", "两次输入的新密码不一致。");
        }
    }

    private static String singleRaw(MultiValueMap<String, String> parameters, String name,
                                    Map<String, String> errors) {
        List<String> values = parameters.get(name);
        if (values != null && values.size() > 1) {
            errors.put(name, "此字段只能提交一个值。");
            return null;
        }
        return values == null || values.isEmpty() ? "" : values.get(0);
    }

    private static String checkedRequired(MultiValueMap<String, String> parameters, String name,
                                          int maxLen, Map<String, String> errors) {
        List<String> values = parameters.get(name);
        if (values != null && values.size() > 1) {
            errors.put(name, "此字段只能提交一个值。");
            return "";
        }
        try {
            return InputChecks.requiredText(name, parameters.getFirst(name), maxLen);
        } catch (BusinessException invalid) {
            errors.put(name, "必填，去除首尾空白后须为 1–" + maxLen + " 个字符。");
            return "";
        }
    }

    private static String checkedOptional(MultiValueMap<String, String> parameters, String name,
                                          int maxLen, Map<String, String> errors) {
        List<String> values = parameters.get(name);
        if (values != null && values.size() > 1) {
            errors.put(name, "此字段只能提交一个值。");
            return "";
        }
        try {
            return InputChecks.text(name, parameters.getFirst(name), 0, maxLen);
        } catch (BusinessException invalid) {
            errors.put(name, "去除首尾空白后不能超过 " + maxLen + " 个字符。");
            return "";
        }
    }

    private static BusinessException conflict(String code, String message) {
        return new BusinessException(HttpStatus.CONFLICT, code, message);
    }
}
