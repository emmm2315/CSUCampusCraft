package org.csucampuscraft.storefront.catalog;

import java.util.List;

public record TopicSection(Category theme, String badge, String subtitle, String story, List<Product> products) {
}
