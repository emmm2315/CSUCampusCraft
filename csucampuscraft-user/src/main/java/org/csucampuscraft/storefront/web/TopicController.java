package org.csucampuscraft.storefront.web;

import org.csucampuscraft.storefront.catalog.CatalogService;
import org.csucampuscraft.storefront.catalog.TopicShowcase;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;

@Controller
public final class TopicController {
    private final CatalogService catalog;

    public TopicController(CatalogService catalog) {
        this.catalog = catalog;
    }

    @GetMapping("/topics")
    public String topics(Model model) {
        TopicShowcase showcase = catalog.topics();
        model.addAttribute("sections", showcase.sections());
        model.addAttribute("graduationBox", showcase.graduationBox());
        model.addAttribute("graduationTheme", showcase.graduationTheme());
        return "topics/index";
    }
}
