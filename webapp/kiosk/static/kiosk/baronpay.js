// Audio Manager for sound effects
const AudioManager = {
    audioContext: null,

    init: function() {
        // Create audio context on first user interaction
        if (!this.audioContext) {
            this.audioContext = new (window.AudioContext || window.webkitAudioContext)();
        }
    },

    // Two-beat lower pitch sound for adding items
    playAddSound: function() {
        this.init();

        // First beat
        const osc1 = this.audioContext.createOscillator();
        const gain1 = this.audioContext.createGain();
        osc1.connect(gain1);
        gain1.connect(this.audioContext.destination);
        osc1.frequency.value = 400;
        osc1.type = 'sine';
        gain1.gain.setValueAtTime(0.3, this.audioContext.currentTime);
        gain1.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.08);
        osc1.start(this.audioContext.currentTime);
        osc1.stop(this.audioContext.currentTime + 0.08);

        // Second beat (higher pitch)
        const osc2 = this.audioContext.createOscillator();
        const gain2 = this.audioContext.createGain();
        osc2.connect(gain2);
        gain2.connect(this.audioContext.destination);
        osc2.frequency.value = 500;
        osc2.type = 'sine';
        const startTime2 = this.audioContext.currentTime + 0.1;
        gain2.gain.setValueAtTime(0.3, startTime2);
        gain2.gain.exponentialRampToValueAtTime(0.01, startTime2 + 0.08);
        osc2.start(startTime2);
        osc2.stop(startTime2 + 0.08);
    },

    // Lower pitch beep for removing items
    playRemoveSound: function() {
        this.init();
        const oscillator = this.audioContext.createOscillator();
        const gainNode = this.audioContext.createGain();

        oscillator.connect(gainNode);
        gainNode.connect(this.audioContext.destination);

        oscillator.frequency.value = 400;
        oscillator.type = 'sine';

        gainNode.gain.setValueAtTime(0.3, this.audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, this.audioContext.currentTime + 0.15);

        oscillator.start(this.audioContext.currentTime);
        oscillator.stop(this.audioContext.currentTime + 0.15);
    },

    // Pleasant ascending tone for card scan
    playCardScanSound: function() {
        this.init();
        const times = [0, 0.08, 0.16];
        const frequencies = [523.25, 659.25, 783.99]; // C5, E5, G5 chord

        times.forEach((time, index) => {
            const oscillator = this.audioContext.createOscillator();
            const gainNode = this.audioContext.createGain();

            oscillator.connect(gainNode);
            gainNode.connect(this.audioContext.destination);

            oscillator.frequency.value = frequencies[index];
            oscillator.type = 'sine';

            const startTime = this.audioContext.currentTime + time;
            gainNode.gain.setValueAtTime(0.25, startTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, startTime + 0.3);

            oscillator.start(startTime);
            oscillator.stop(startTime + 0.3);
        });
    },

    // Cheerful jingle for checkout complete
    playCheckoutSound: function() {
        this.init();
        // Play a happy melody: C5, E5, G5, C6
        const melody = [
            { freq: 523.25, time: 0, duration: 0.15 },    // C5
            { freq: 659.25, time: 0.15, duration: 0.15 },  // E5
            { freq: 783.99, time: 0.3, duration: 0.15 },   // G5
            { freq: 1046.50, time: 0.45, duration: 0.4 }   // C6
        ];

        melody.forEach(note => {
            const oscillator = this.audioContext.createOscillator();
            const gainNode = this.audioContext.createGain();

            oscillator.connect(gainNode);
            gainNode.connect(this.audioContext.destination);

            oscillator.frequency.value = note.freq;
            oscillator.type = 'triangle';

            const startTime = this.audioContext.currentTime + note.time;
            gainNode.gain.setValueAtTime(0.3, startTime);
            gainNode.gain.exponentialRampToValueAtTime(0.01, startTime + note.duration);

            oscillator.start(startTime);
            oscillator.stop(startTime + note.duration);
        });
    }
};

// Create an empty cart
function createEmptyCart() {
    return{'id': -1, 'cart_items': [], 'total_price': "0.00", 'card_number': ''}
}

// Reusable function for getting out CSRF
function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== "") {
        const cookies = document.cookie.split(";");
        for (let i = 0; i < cookies.length; i++) {
            const cookie = cookies[i].trim();
            // Does this cookie string begin with the name we want?
            if (cookie.substring(0, name.length + 1) === (name + "=")) {
                cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                break;
            }
        }
    }
    return cookieValue;
}

// Ensure card scanning input stays focused (but don't interfere with other inputs)
function ensureInputFocus() {
    const hiddenInput = $("#hidden-input");
    const activeElement = document.activeElement;
    
    // Don't force focus if user is typing in another input field
    if (activeElement && (activeElement.tagName === 'INPUT' || activeElement.tagName === 'TEXTAREA') && activeElement !== hiddenInput[0]) {
        return;
    }
    
    // Use setTimeout to ensure this runs after any DOM updates
    setTimeout(() => {
        hiddenInput.focus();
    }, 10);
}

// Re-render the cart and checkout information
function updateCart(current_cart) {
    let cart_list = "";

    // Make Checkout button interactable or not
    const finishBtn = $("#finish-btn");
    if (current_cart.card_number === "") {
        finishBtn.removeClass("bg-blue-600 hover:bg-blue-700 text-white shadow-lg hover:shadow-xl cursor-pointer checkout-button")
                 .addClass("bg-gray-400 text-gray-600 cursor-not-allowed")
                 .html("Scan Card");
    } else {
        finishBtn.addClass("bg-blue-600 hover:bg-blue-700 text-white shadow-lg hover:shadow-xl cursor-pointer checkout-button")
                 .removeClass("bg-gray-400 text-gray-600 cursor-not-allowed")
                 .html("Checkout");
    }

    // Show/hide balance and payment section based on card scan
    if (current_cart.card_number !== "") {
        $("#balance-display").show();
        $("#payment-section").show();
        const balance = parseFloat(current_cart.balance || 0);
        $("#card-balance").text(balance.toFixed(2));
        $("#full-balance-amount").text(balance.toFixed(2));
    } else {
        $("#balance-display").hide();
        $("#payment-section").hide();
        $("#card-balance").text("0.00");
        $("#full-balance-amount").text("0.00");
        $("#payment-amount").val("");
    }

    // Show items in the cart
    current_cart.cart_items.forEach(item => {
        let money_color = item.discount_text ? "text-orange-500" : "text-green-600";
        cart_list += `<li class="flex justify-between items-center p-4 bg-gray-50 rounded-lg border border-gray-200">
                        <span class="text-lg"><span class="${money_color} font-semibold">$${item.price}</span> - ${item.name}</span>
                        <button class="delete-item bg-red-500 hover:bg-red-600 text-white px-3 py-1 rounded-md font-medium transition-colors duration-200" data-cart-item-id="${item.id}">×</button>
                      </li>`;
    });
    $("#cart-list").html(cart_list);
    
    // Update total price
    $("#total-price").text(current_cart.total_price);

    // Ensure input focus after DOM updates
    ensureInputFocus();
}

function showNotification(notification_text, is_error = false) {
    const notification = $("#checkout-notification");
    notification.html(notification_text);
    notification.removeClass("bg-green-500 bg-red-500");
    if (is_error) {
        notification.addClass("bg-red-500");
    } else {
        notification.addClass("bg-green-500");
    }
    notification.removeClass("opacity-0").addClass("opacity-100");
    setTimeout(() => {
        notification.removeClass("opacity-100").addClass("opacity-0");
        // Ensure input focus is restored after notification disappears
        ensureInputFocus();
    }, 2500);
}

function exportData() {
    $.ajax({
        url: "export_data",
        type: "POST",
        headers: { "X-CSRFToken": getCookie("csrftoken") },
        success: function(data, status, xhr) {
            // Trigger file download
            const blob = new Blob([data], { type: 'text/csv' });
            const url = window.URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url;
            a.download = 'cleanpay_export.csv';
            document.body.appendChild(a);
            a.click();
            window.URL.revokeObjectURL(url);
            document.body.removeChild(a);
            
            showNotification("Data exported successfully!");
            // Ensure input focus after download
            setTimeout(ensureInputFocus, 500);
        },
        error: function(xhr) {
            let errorMsg = "Export failed";
            try {
                const response = JSON.parse(xhr.responseText);
                if (response.error) {
                    errorMsg = response.error;
                }
            } catch (e) {}
            showNotification(errorMsg, true);
        }
    });
}

// Adjust product card font size on load and when resizing
function adjustH5FontSize() {
    document.querySelectorAll(".product-card h5").forEach(h5 => {
        let parentWidth = h5.parentElement.clientWidth - 32; // Account for padding
        let fontSize = 18; // Start with Tailwind's lg size
        h5.style.fontSize = fontSize + "px";
        h5.style.whiteSpace = "nowrap"; // Ensure single-line text

        // Create a temporary span to measure text width
        let span = document.createElement("span");
        span.style.position = "absolute";
        span.style.visibility = "hidden";
        span.style.whiteSpace = "nowrap";
        span.style.fontSize = fontSize + "px";
        span.innerText = h5.innerText;
        document.body.appendChild(span);

        // Reduce font size until text fits within the parent width
        while (span.offsetWidth > parentWidth && fontSize > 12) {
            fontSize--;
            span.style.fontSize = fontSize + "px";
            h5.style.fontSize = fontSize + "px";
        }

        document.body.removeChild(span); // Clean up temporary span
    });
}

// Adjust font size on load and when resizing
window.addEventListener("load", adjustH5FontSize);
window.addEventListener("resize", adjustH5FontSize);

$(document).ready(function() {
    // Initialize
    var current_cart = createEmptyCart();


    // Add item to cart
    $("#product-list").on("click", ".product-card", function() {
        $.ajax({
            url: "add_to_cart",
            type: "POST",
            dataType: "json",
            headers: { "X-Requested-With": "XMLHttpRequest", "X-CSRFToken": getCookie("csrftoken") },
            data: JSON.stringify({ 'cart_id': current_cart.id, 'product_id': $(this).data("product-id") }),
            success: (data) => {
                if (data.error) {
                    showNotification("Error: " + data.error, true);
                } else {
                    current_cart = data;
                    updateCart(current_cart);
                    AudioManager.playAddSound();
                }
            },
            error: (error) => {
                showNotification("Failed to add item", true);
            }
        });
    });

    // Remove item from cart
    $("#cart-list").on("click", ".delete-item", function() {
        $.ajax({
            url: "remove_from_cart",
            type: "POST",
            dataType: "json",
            headers: { "X-Requested-With": "XMLHttpRequest", "X-CSRFToken": getCookie("csrftoken") },
            data: JSON.stringify({ 'cart_id': current_cart.id, 'cart_item_id': $(this).data("cart-item-id") }),
            success: (data) => {
                if (data.error) {
                    showNotification("Error: " + data.error, true);
                } else {
                    current_cart = data;
                    updateCart(current_cart);
                    AudioManager.playRemoveSound();
                }
            },
            error: (error) => {
                showNotification("Failed to remove item", true);
            }
        });
    });

    // Discard the cart
    $("#cancel-btn").click(function() {
        
        // Send the complete call
        $.ajax({
            url: "finish_cart",
            type: "POST",
            dataType: "json",
            headers: { "X-Requested-With": "XMLHttpRequest", "X-CSRFToken": getCookie("csrftoken") },
            data: JSON.stringify({ 'cart_id': current_cart.id, 'completion_status': 'canceled' }),
            success: (data) => {
                if (!data.error) {
                    showNotification("Canceled");
                    // Reset cart after successful cancel
                    current_cart = createEmptyCart();
                    updateCart(current_cart);
                    // Ensure input stays focused for next card scan
                    ensureInputFocus();
                }
            },
            error: (error) => {
                showNotification("Failed to cancel", true);
            }
        });
    });

    // Export data
    $("#export-btn").click(function() {
        $.ajax({
            url: "export_data",
            type: "POST",
            headers: { "X-Requested-With": "XMLHttpRequest", "X-CSRFToken": getCookie("csrftoken") },
            success: (data) => {
                showNotification("Export started. Download will begin.");
                // Trigger download via fetch
                fetch("export_data", {
                    method: "POST",
                    headers: {
                        "X-CSRFToken": getCookie("csrftoken"),
                        "X-Requested-With": "XMLHttpRequest"
                    }
                })
                .then(response => response.blob())
                .then(blob => {
                    const a = document.createElement('a');
                    const url = window.URL.createObjectURL(blob);
                    a.href = url;
                    a.download = 'cleanpay_export.csv';
                    document.body.appendChild(a);
                    a.click();
                    window.URL.revokeObjectURL(url);
                    document.body.removeChild(a);
                    // Reset cart after export
                    current_cart = createEmptyCart();
                    updateCart(current_cart);
                    ensureInputFocus();
                });
            },
            error: (error) => {
                showNotification("Export failed", true);
            }
        });
    });

    // Finish the checkout
    $("#finish-btn").click(function() {

        // This button only works if a card has been scanned
        if (! $(this).hasClass("checkout-button")) {return;}

        // Send the complete call
        $.ajax({
            url: "finish_cart",
            type: "POST",
            dataType: "json",
            headers: { "X-Requested-With": "XMLHttpRequest", "X-CSRFToken": getCookie("csrftoken") },
            data: JSON.stringify({ 'cart_id': current_cart.id, 'completion_status': 'complete' }),
            success: (data) => {
                if (data.error) {
                    showNotification("Error: " + data.error, true);
                } else {
                    showNotification("Complete!");
                    AudioManager.playCheckoutSound();
                    // Reset cart after successful checkout
                    current_cart = createEmptyCart();
                    updateCart(current_cart);
                    // Ensure input stays focused for next card scan
                    ensureInputFocus();
                }
            },
            error: (error) => {
                showNotification("Checkout failed", true);
            }
        });
    });

    // The hidden admin button sends you to the Django admin site
    $("#hidden-admin-button").click(function() {

        // A scanned card is required as it will be the username and password
        if (current_cart.card_number !== "") {

            document.getElementById("admin-username").value = current_cart.card_number;
            document.getElementById("admin-password").value = current_cart.card_number;
            document.getElementById("csrf-token").value = getCookie("csrftoken");

            // Submit the form
            document.getElementById("admin-login-form").submit();
        }

    });

    // Export data button
    $("#hidden-export-button").click(function() {
        exportData();
    });

    // Payment functionality
    $("#payment-btn").click(function() {
        const paymentAmount = parseFloat($("#payment-amount").val());
        const cardNumber = (current_cart.card_number || "").trim();

        if (!cardNumber) {
            showNotification("Please scan a card first", true);
            return;
        }

        if (!paymentAmount || paymentAmount <= 0) {
            showNotification("Please enter a valid payment amount", true);
            return;
        }

        $.ajax({
            url: "add_payment",
            type: "POST",
            dataType: "json",
            headers: { "X-Requested-With": "XMLHttpRequest", "X-CSRFToken": getCookie("csrftoken") },
            data: JSON.stringify({ 'card_number': cardNumber, 'payment_amount': paymentAmount }),
            success: (data) => {
                if (data.error) {
                    showNotification("Payment error: " + data.error, true);
                } else {
                    showNotification(`Payment of $${data.payment_applied} applied! Balance: $${data.old_balance || '0.00'} → $${data.new_balance}`);
                    // Update the balance display with proper formatting
                    $("#card-balance").text(parseFloat(data.new_balance).toFixed(2));
                    $("#full-balance-amount").text(parseFloat(data.new_balance).toFixed(2));
                    // Clear payment input
                    $("#payment-amount").val("");
                    // Update current_cart balance
                    current_cart.balance = data.new_balance;
                }
            },
            error: (error) => {
                console.log("Payment error:", error);
                let errorMsg = "Payment failed";
                try {
                    const response = JSON.parse(error.responseText);
                    if (response.error) {
                        errorMsg = response.error;
                    }
                } catch (e) {
                    errorMsg = "Network error or server issue";
                }
                showNotification(errorMsg, true);
            }
        });
    });

    // Pay full balance functionality
    $("#pay-balance-btn").click(function() {
        const cardNumber = (current_cart.card_number || "").trim();
        const currentBalance = parseFloat(current_cart.balance || 0);

        if (!cardNumber) {
            showNotification("Please scan a card first", true);
            return;
        }

        if (currentBalance <= 0) {
            showNotification("Balance is already zero or negative", true);
            return;
        }

        // Confirm payment
        if (!confirm(`Pay full balance of $${currentBalance.toFixed(2)}?`)) {
            return;
        }

        $.ajax({
            url: "add_payment",
            type: "POST",
            dataType: "json",
            headers: { "X-Requested-With": "XMLHttpRequest", "X-CSRFToken": getCookie("csrftoken") },
            data: JSON.stringify({ 'card_number': cardNumber, 'payment_amount': currentBalance }),
            success: (data) => {
                if (data.error) {
                    showNotification("Payment error: " + data.error, true);
                } else {
                    showNotification(`Full balance paid! Balance: $${data.old_balance} → $${data.new_balance}`);
                    // Update the balance display with proper formatting
                    $("#card-balance").text(parseFloat(data.new_balance).toFixed(2));
                    $("#full-balance-amount").text(parseFloat(data.new_balance).toFixed(2));
                    // Clear payment input
                    $("#payment-amount").val("");
                    // Update current_cart balance
                    current_cart.balance = data.new_balance;
                }
            },
            error: (error) => {
                console.log("Payment error:", error);
                let errorMsg = "Payment failed";
                try {
                    const response = JSON.parse(error.responseText);
                    if (response.error) {
                        errorMsg = response.error;
                    }
                } catch (e) {
                    errorMsg = "Network error or server issue";
                }
                showNotification(errorMsg, true);
            }
        });
    });

    // Cosntantly refocus the hidden text input for scanning cards (less aggressive)
    let inputTimer;
    function focusHiddenInput() {
        ensureInputFocus();
    }
    // Less frequent focus checks to avoid interfering with other inputs
    setInterval(focusHiddenInput, 1000);
    focusHiddenInput();

    // Ensure focus is restored when window regains focus
    $(window).on('focus', function() {
        ensureInputFocus();
    });

    // Set the cart's card number if we get a reasonable card number length
    $("#hidden-input").on("input", function() {
        clearTimeout(inputTimer);
        inputTimer = setTimeout(() => {
            let inputValue = $(this).val().trim();
            if (inputValue.length >= 4 && inputValue.length <= 20) {
        
                // Let the API know we got a valid card number
                $.ajax({
                    url: "card_scanned",
                    type: "POST",
                    dataType: "json",
                    headers: { "X-Requested-With": "XMLHttpRequest", "X-CSRFToken": getCookie("csrftoken") },
                    data: JSON.stringify({ 'cart_id': current_cart.id, 'card_number': inputValue }),
                    success: (data) => {
                        if (data.error) {
                            showNotification("Card scan error: " + data.error, true);
                            // Clear input on error
                            $(this).val("");
                            // Restore focus
                            ensureInputFocus();
                        } else {
                            current_cart = data;
                            updateCart(current_cart);
                            AudioManager.playCardScanSound();
                            // Clear input immediately after successful scan
                            $(this).val("");
                            // Ensure input stays focused
                            ensureInputFocus();
                        }
                    },
                    error: (error) => {
                        showNotification("Card scan failed", true);
                        // Clear input on error
                        $(this).val("");
                        // Restore focus
                        ensureInputFocus();
                    }
                });

            }
        }, 200);
    });

});