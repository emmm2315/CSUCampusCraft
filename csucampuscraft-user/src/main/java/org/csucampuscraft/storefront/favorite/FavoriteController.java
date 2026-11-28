package org.csucampuscraft.storefront.favorite;

import jakarta.servlet.http.HttpServletRequest;
import org.csucampuscraft.storefront.auth.SessionExpiredException;
import org.csucampuscraft.storefront.auth.SessionIdentity;
import org.csucampuscraft.storefront.auth.SessionSupport;
import org.csucampuscraft.storefront.foundation.security.ReturnUrlPolicy;
import org.csucampuscraft.storefront.foundation.validation.InputChecks;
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
public final class FavoriteController {
    private final FavoriteService favorites;
    private final SessionSupport sessions;
    private final ReturnUrlPolicy returns;

    public FavoriteController(FavoriteService favorites, SessionSupport sessions, ReturnUrlPolicy returns) {
        this.favorites = favorites;
        this.sessions = sessions;
        this.returns = returns;
    }

    @GetMapping("/favorites")
    public ModelAndView list(HttpServletRequest request) {
        long userId = actor(request).userId();
        ModelAndView view = new ModelAndView("favorites/index");
        view.addObject("favorites", favorites.list(userId));
        return view;
    }

    @PostMapping("/favorites/toggle")
    public ModelAndView toggle(@RequestParam MultiValueMap<String, String> parameters,
                               HttpServletRequest request, RedirectAttributes feedback) {
        SessionIdentity actor = actor(request);
        long productId = InputChecks.longInteger("productId", parameters.getFirst("productId"), 1, Long.MAX_VALUE);
        boolean added = favorites.toggle(actor, productId);
        feedback.addFlashAttribute("globalMessage", added ? "已加入我的心愿单。" : "已从心愿单中移除。");
        String target = returns.resolve(parameters.getFirst("returnUrl"), "/products/" + productId);
        return seeOther(target);
    }

    @PostMapping("/favorites/{productId}/remove")
    public ModelAndView remove(@PathVariable("productId") String rawProductId,
                               HttpServletRequest request, RedirectAttributes feedback) {
        SessionIdentity actor = actor(request);
        long productId = InputChecks.longInteger("productId", rawProductId, 1, Long.MAX_VALUE);
        favorites.remove(actor, productId);
        feedback.addFlashAttribute("globalMessage", "已从心愿单移除该商品。");
        return seeOther("/favorites");
    }

    private SessionIdentity actor(HttpServletRequest request) {
        SessionIdentity identity = sessions.identity(request);
        if (identity == null) throw new SessionExpiredException();
        return identity;
    }

    private static ModelAndView seeOther(String target) {
        RedirectView redirect = new RedirectView(target, true);
        redirect.setStatusCode(HttpStatus.SEE_OTHER);
        redirect.setExposeModelAttributes(false);
        return new ModelAndView(redirect);
    }
}
