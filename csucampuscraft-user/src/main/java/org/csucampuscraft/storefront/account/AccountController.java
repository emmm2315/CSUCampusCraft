package org.csucampuscraft.storefront.account;

import jakarta.servlet.http.HttpServletRequest;
import java.util.List;
import java.util.Map;
import org.csucampuscraft.storefront.auth.SessionExpiredException;
import org.csucampuscraft.storefront.auth.SessionIdentity;
import org.csucampuscraft.storefront.auth.SessionSupport;
import org.csucampuscraft.storefront.auth.StoreUser;
import org.csucampuscraft.storefront.favorite.FavoriteService;
import org.csucampuscraft.storefront.foundation.validation.InputChecks;
import org.csucampuscraft.storefront.foundation.web.BusinessException;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Controller;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.servlet.ModelAndView;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;
import org.springframework.web.servlet.view.RedirectView;

@Controller
public final class AccountController {
    private final AccountService accounts;
    private final FavoriteService favorites;
    private final SessionSupport sessions;

    public AccountController(AccountService accounts, FavoriteService favorites, SessionSupport sessions) {
        this.accounts = accounts;
        this.favorites = favorites;
        this.sessions = sessions;
    }

    @GetMapping("/account")
    public ModelAndView profilePage(HttpServletRequest request) {
        long userId = actor(request).userId();
        AccountProfile profile = accounts.readProfile(userId);
        return renderProfile(profile, ProfileForm.from(profile), Map.of(), null);
    }

    @PostMapping("/account/profile")
    public ModelAndView updateProfile(@RequestParam MultiValueMap<String, String> parameters,
                                      HttpServletRequest request, RedirectAttributes feedback) {
        SessionIdentity actor = actor(request);
        ProfileForm submitted = new ProfileForm(
                first(parameters, "displayName"),
                first(parameters, "email"),
                first(parameters, "phone")
        );
        try {
            StoreUser refreshed = accounts.updateProfile(actor, parameters);
            sessions.refreshIdentity(request, refreshed);
            feedback.addFlashAttribute("globalMessage", "个人资料已保存，历史订单中的收货快照不受影响。");
            return seeOther("/account");
        } catch (BusinessException failure) {
            if (failure.getStatus() != HttpStatus.BAD_REQUEST && failure.getStatus() != HttpStatus.CONFLICT) {
                throw failure;
            }
            AccountProfile profile = accounts.readProfile(actor.userId());
            return renderProfile(profile, submitted, failure.getFieldErrors(), failure);
        }
    }

    @GetMapping("/account/password")
    public ModelAndView passwordPage(HttpServletRequest request) {
        actor(request);
        ModelAndView view = new ModelAndView("account/password");
        view.addObject("fieldErrors", Map.of());
        view.addObject("errorAnchors", Map.of());
        return view;
    }

    @PostMapping("/account/password")
    public ModelAndView updatePassword(@RequestParam MultiValueMap<String, String> parameters,
                                       HttpServletRequest request, RedirectAttributes feedback) {
        SessionIdentity actor = actor(request);
        try {
            accounts.changePassword(actor, parameters);
            sessions.clear(request);
            feedback.addFlashAttribute("globalMessage", "密码已成功修改，请使用新密码重新登录。");
            return seeOther("/login");
        } catch (BusinessException failure) {
            if (failure.getStatus() != HttpStatus.BAD_REQUEST && failure.getStatus() != HttpStatus.CONFLICT) {
                throw failure;
            }
            ModelAndView view = new ModelAndView("account/password");
            view.setStatus(failure.getStatus());
            view.addObject("fieldErrors", failure.getFieldErrors());
            view.addObject("errorAnchors", failure.getFieldErrors());
            view.addObject("globalError", failure.getMessage());
            view.addObject("errorStatus", failure.getStatus().value());
            view.addObject("errorCode", failure.getCode());
            return view;
        }
    }

    @GetMapping("/account/addresses")
    public ModelAndView addressesPage(HttpServletRequest request) {
        long userId = actor(request).userId();
        return renderAddresses(accounts.listAddresses(userId), AddressForm.empty(), Map.of(), null);
    }

    @PostMapping("/account/addresses")
    public ModelAndView addAddress(@RequestParam MultiValueMap<String, String> parameters,
                                   HttpServletRequest request, RedirectAttributes feedback) {
        SessionIdentity actor = actor(request);
        AddressForm submitted = new AddressForm(
                first(parameters, "label"),
                first(parameters, "receiverName"),
                first(parameters, "receiverPhone"),
                first(parameters, "receiverAddress"),
                "true".equalsIgnoreCase(parameters.getFirst("defaultAddress"))
                        || "on".equalsIgnoreCase(parameters.getFirst("defaultAddress"))
        );
        try {
            accounts.addAddress(actor, parameters);
            feedback.addFlashAttribute("globalMessage", "常用收货地址已保存，可在结算确认页一键填入。");
            return seeOther("/account/addresses");
        } catch (BusinessException failure) {
            if (failure.getStatus() != HttpStatus.BAD_REQUEST && failure.getStatus() != HttpStatus.CONFLICT) {
                throw failure;
            }
            return renderAddresses(accounts.listAddresses(actor.userId()), submitted, failure.getFieldErrors(), failure);
        }
    }

    @PostMapping("/account/addresses/{addressId}/default")
    public ModelAndView setDefaultAddress(@PathVariable("addressId") String rawId,
                                          HttpServletRequest request, RedirectAttributes feedback) {
        SessionIdentity actor = actor(request);
        long id = InputChecks.longInteger("addressId", rawId, 1, Long.MAX_VALUE);
        accounts.makeDefaultAddress(actor, id);
        feedback.addFlashAttribute("globalMessage", "默认收货地址已更新。");
        return seeOther("/account/addresses");
    }

    @PostMapping("/account/addresses/{addressId}/remove")
    public ModelAndView removeAddress(@PathVariable("addressId") String rawId,
                                      HttpServletRequest request, RedirectAttributes feedback) {
        SessionIdentity actor = actor(request);
        long id = InputChecks.longInteger("addressId", rawId, 1, Long.MAX_VALUE);
        accounts.removeAddress(actor, id);
        feedback.addFlashAttribute("globalMessage", "收货地址已删除，已提交订单的历史收货快照不受影响。");
        return seeOther("/account/addresses");
    }

    private ModelAndView renderProfile(AccountProfile profile, ProfileForm form,
                                       Map<String, String> errors, BusinessException failure) {
        ModelAndView view = new ModelAndView("account/profile");
        view.addObject("profile", profile);
        view.addObject("profileForm", form);
        view.addObject("orderCount", accounts.countOrders(profile.getId()));
        view.addObject("addressCount", accounts.listAddressesSafe(profile.getId()).size());
        view.addObject("favoriteCount", favorites.countForUserSafe(profile.getId()));
        view.addObject("fieldErrors", errors);
        view.addObject("errorAnchors", errors);
        if (failure != null) {
            view.setStatus(failure.getStatus());
            view.addObject("globalError", failure.getMessage());
            view.addObject("errorStatus", failure.getStatus().value());
            view.addObject("errorCode", failure.getCode());
        }
        return view;
    }

    private static ModelAndView renderAddresses(List<UserAddress> addresses, AddressForm form,
                                                Map<String, String> errors, BusinessException failure) {
        ModelAndView view = new ModelAndView("account/addresses");
        view.addObject("addresses", addresses);
        view.addObject("addressForm", form);
        view.addObject("fieldErrors", errors);
        view.addObject("errorAnchors", errors);
        if (failure != null) {
            view.setStatus(failure.getStatus());
            view.addObject("globalError", failure.getMessage());
            view.addObject("errorStatus", failure.getStatus().value());
            view.addObject("errorCode", failure.getCode());
        }
        return view;
    }

    private SessionIdentity actor(HttpServletRequest request) {
        SessionIdentity identity = sessions.identity(request);
        if (identity == null) throw new SessionExpiredException();
        return identity;
    }

    private static String first(MultiValueMap<String, String> params, String key) {
        String v = params.getFirst(key);
        return v == null ? "" : v;
    }

    private static ModelAndView seeOther(String path) {
        RedirectView redirect = new RedirectView(path, true);
        redirect.setStatusCode(HttpStatus.SEE_OTHER);
        redirect.setExposeModelAttributes(false);
        return new ModelAndView(redirect);
    }
}
