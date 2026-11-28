package org.csucampuscraft.storefront.account;

public record AddressForm(String label, String receiverName, String receiverPhone,
                          String receiverAddress, boolean defaultAddress) {
    public static AddressForm empty() {
        return new AddressForm("潇湘宿舍", "", "", "", false);
    }
}
