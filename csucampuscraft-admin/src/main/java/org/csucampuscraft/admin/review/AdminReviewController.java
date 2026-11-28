package org.csucampuscraft.admin.review;

import jakarta.servlet.http.HttpServletRequest;
import java.util.Map;
import java.util.Set;
import org.csucampuscraft.admin.auth.SessionExpiredException;
import org.csucampuscraft.admin.auth.SessionIdentity;
import org.csucampuscraft.admin.auth.SessionSupport;
import org.csucampuscraft.admin.foundation.validation.InputChecks;
import org.csucampuscraft.admin.foundation.web.BusinessException;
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
public final class AdminReviewController {
    private final AdminReviewService reviews;
    private final SessionSupport sessions;

    public AdminReviewController(AdminReviewService reviews, SessionSupport sessions) {
        this.reviews = reviews;
        this.sessions = sessions;
    }

    @GetMapping("/reviews")
    public ModelAndView list(@RequestParam MultiValueMap<String, String> parameters) {
        for (String field : Set.of("q", "status", "unreplied", "page", "size")) {
            if (parameters.containsKey(field) && parameters.get(field).size() > 1) {
                throw new BusinessException(HttpStatus.BAD_REQUEST, "DUPLICATE_QUERY_FIELD",
                        "查询字段只能提交一个值。", Map.of(field, "请只提交一个值。"));
            }
        }
        AdminReviewQuery query = AdminReviewQuery.bind(
                parameters.getFirst("q"),
                parameters.getFirst("status"),
                parameters.getFirst("unreplied"),
                parameters.getFirst("page"),
                parameters.getFirst("size")
        );
        AdminReviewPage page = reviews.list(query);
        ModelAndView view = new ModelAndView("reviews/index");
        view.addObject("reviewPage", page);
        view.addObject("query", query);
        return view;
    }

    @PostMapping("/reviews/{reviewId}/status")
    public ModelAndView changeStatus(@PathVariable("reviewId") String rawId,
                                     @RequestParam MultiValueMap<String, String> parameters,
                                     HttpServletRequest request, RedirectAttributes feedback) {
        SessionIdentity actor = actor(request);
        long id = InputChecks.longInteger("reviewId", rawId, 1, Long.MAX_VALUE);
        String target = parameters.getFirst("targetStatus");
        reviews.changeStatus(actor, id, target);
        feedback.addFlashAttribute("globalMessage",
                "HIDDEN".equals(target) ? "该条评价已隐藏，不再于前台展示。" : "该条评价已恢复公开展示。");
        return seeOther("/reviews");
    }

    @PostMapping("/reviews/{reviewId}/reply")
    public ModelAndView reply(@PathVariable("reviewId") String rawId,
                              @RequestParam MultiValueMap<String, String> parameters,
                              HttpServletRequest request, RedirectAttributes feedback) {
        SessionIdentity actor = actor(request);
        long id = InputChecks.longInteger("reviewId", rawId, 1, Long.MAX_VALUE);
        String replyText = parameters.getFirst("adminReply");
        reviews.reply(actor, id, replyText);
        feedback.addFlashAttribute("globalMessage",
                replyText == null || replyText.isBlank() ? "已清空官方回复。" : "官方回复已保存并同步至商品详情。");
        return seeOther("/reviews");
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
