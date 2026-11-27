package org.csucampuscraft.storefront.review;

import jakarta.servlet.http.HttpServletRequest;
import org.csucampuscraft.storefront.auth.SessionExpiredException;
import org.csucampuscraft.storefront.auth.SessionIdentity;
import org.csucampuscraft.storefront.auth.SessionSupport;
import org.csucampuscraft.storefront.foundation.validation.InputChecks;
import org.csucampuscraft.storefront.foundation.web.BusinessException;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Controller;
import org.springframework.util.MultiValueMap;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.servlet.ModelAndView;
import org.springframework.web.servlet.mvc.support.RedirectAttributes;
import org.springframework.web.servlet.view.RedirectView;

@Controller
public final class ReviewController {
    private final ReviewService reviews;
    private final SessionSupport sessions;

    public ReviewController(ReviewService reviews, SessionSupport sessions) {
        this.reviews = reviews;
        this.sessions = sessions;
    }

    @PostMapping("/orders/{orderNo}/items/{itemId}/review")
    public ModelAndView submit(@PathVariable("orderNo") String orderNo,
                               @PathVariable("itemId") String rawItemId,
                               @RequestParam MultiValueMap<String, String> parameters,
                               HttpServletRequest request, RedirectAttributes feedback) {
        SessionIdentity actor = actor(request);
        long itemId = InputChecks.longInteger("itemId", rawItemId, 1, Long.MAX_VALUE);
        try {
            reviews.submit(actor, orderNo, itemId, parameters);
            feedback.addFlashAttribute("globalMessage", "感谢你的评价！评价已同步展示在该商品详情页。");
            return redirect(orderNo);
        } catch (BusinessException failure) {
            if (failure.getStatus() == HttpStatus.BAD_REQUEST || failure.getStatus() == HttpStatus.CONFLICT) {
                feedback.addFlashAttribute("globalError", failure.getMessage());
                return redirect(orderNo);
            }
            throw failure;
        }
    }

    private SessionIdentity actor(HttpServletRequest request) {
        SessionIdentity identity = sessions.identity(request);
        if (identity == null) throw new SessionExpiredException();
        return identity;
    }

    private static ModelAndView redirect(String orderNo) {
        RedirectView redirect = new RedirectView("/orders/" + orderNo, true);
        redirect.setStatusCode(HttpStatus.SEE_OTHER);
        redirect.setExposeModelAttributes(false);
        return new ModelAndView(redirect);
    }
}
